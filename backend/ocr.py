"""
OCR pipeline for product packaging images.

Runs PaddleOCR across one or more images, with light preprocessing,
per-image results (including bounding boxes), and a combined product text.
"""
from __future__ import annotations

import logging
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_OCR = None


def _get_ocr():
    global _OCR
    if _OCR is not None:
        return _OCR
    try:
        from paddleocr import PaddleOCR
        _OCR = PaddleOCR(
            use_angle_cls=False,
            lang="en",
            show_log=False,
        )
        return _OCR
    except Exception as exc:
        logger.warning("PaddleOCR initialization failed (%s); will attempt fallback if available.", exc)
        return None


def assess_image_quality(image_path: str) -> List[str]:
    """Return human-readable quality warnings for a packaging photo."""
    return []


def _preprocess_image(image_path: str) -> str:
    """Boost contrast/size for OCR. Returns a temp path or the original path."""
    try:
        from PIL import Image, ImageOps, ImageEnhance

        img = Image.open(image_path)
        img = img.convert("RGB")
        w, h = img.size
        min_side = min(w, h)
        if min_side < 900:
            scale = 900 / max(min_side, 1)
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        img = ImageOps.autocontrast(img)
        img = ImageEnhance.Contrast(img).enhance(1.25)
        img = ImageEnhance.Sharpness(img).enhance(1.15)
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        img.save(tmp.name, format="PNG")
        tmp.close()
        return tmp.name
    except Exception as exc:
        logger.warning("Preprocess skipped for %s: %s", image_path, exc)
        return image_path


def _box_to_norm(box: Any, width: int, height: int) -> Optional[List[float]]:
    try:
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        if not width or not height:
            return None
        return [
            max(0.0, min(xs) / width),
            max(0.0, min(ys) / height),
            min(1.0, max(xs) / width),
            min(1.0, max(ys) / height),
        ]
    except Exception:
        return None


def _iter_ocr_lines(result: Any):
    """Yield (box, text, confidence) from PaddleOCR output variants."""
    if not result:
        return
    pages = result
    if isinstance(result, dict):
        pages = [result]
    for page in pages:
        if not page:
            continue
        if isinstance(page, dict):
            rec_texts = page.get("rec_texts") or page.get("text") or []
            rec_scores = page.get("rec_scores") or page.get("scores") or []
            rec_boxes = page.get("rec_polys") or page.get("dt_polys") or page.get("boxes") or []
            for i, text in enumerate(rec_texts):
                conf = rec_scores[i] if i < len(rec_scores) else 0.0
                box = rec_boxes[i] if i < len(rec_boxes) else None
                yield box, str(text), float(conf or 0)
            continue
        for line in page:
            try:
                box, payload = line[0], line[1]
                text, conf = payload[0], float(payload[1])
                yield box, str(text), conf
            except Exception:
                continue


def extract_ocr_from_image(image_path: str, label: str = "") -> Dict[str, Any]:
    """
    OCR a single image. Returns text, line boxes, confidence, and warnings.
    """
    filename = Path(image_path).name if image_path else ""
    empty = {
        "filename": filename,
        "path": image_path,
        "label": label,
        "text": "",
        "lines": [],
        "mean_confidence": 0.0,
        "warnings": [],
        "ok": False,
    }
    if not image_path or not Path(image_path).exists():
        empty["warnings"] = ["Image file was not found."]
        return empty

    warnings = assess_image_quality(image_path)
    ocr_path = _preprocess_image(image_path)
    width = height = 0
    try:
        from PIL import Image
        with Image.open(image_path) as im:
            width, height = im.size
    except Exception:
        pass

    try:
        engine = _get_ocr()
        lines: List[Dict[str, Any]] = []
        texts: List[str] = []
        confs: List[float] = []

        if engine is not None:
            result = engine.ocr(ocr_path, cls=False)
            for box, text, conf in _iter_ocr_lines(result):
                if not text or not str(text).strip():
                    continue
                cleaned = str(text).strip()
                texts.append(cleaned)
                confs.append(conf)
                lines.append({
                    "text": cleaned,
                    "confidence": round(conf, 4),
                    "bbox": _box_to_norm(box, width, height),
                })
        else:
            try:
                import os
                import pytesseract
                if os.getenv("TESSERACT_PATH"):
                    pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_PATH")
                from PIL import Image as _PILImage
                with _PILImage.open(ocr_path) as im:
                    data = pytesseract.image_to_data(im, output_type=pytesseract.Output.DICT)
                    n_boxes = len(data.get("text", []))
                    for i in range(n_boxes):
                        t = (data["text"][i] or "").strip()
                        if not t:
                            continue
                        c = float(data["conf"][i]) / 100.0 if str(data["conf"][i]) != "-1" else 0.5
                        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
                        texts.append(t)
                        confs.append(max(0.0, min(1.0, c)))
                        lines.append({
                            "text": t,
                            "confidence": round(max(0.0, min(1.0, c)), 4),
                            "bbox": [x / width, y / height, (x + w) / width, (y + h) / height] if width and height else None,
                        })
            except Exception as e:
                logger.error("Tesseract fallback failed", exc_info=True)
        combined = "\n".join(texts)
        mean_conf = sum(confs) / len(confs) if confs else 0.0
        logger.info("OCR extracted %d characters from %s", len(combined), image_path)
        return {
            "filename": filename,
            "path": image_path,
            "label": label,
            "text": combined,
            "lines": lines,
            "mean_confidence": round(mean_conf, 4),
            "warnings": [],
            "ok": bool(combined),
        }
    except Exception as exc:
        logger.error("OCR failed for %s: %s", image_path, exc)
        return {
            "filename": filename,
            "path": image_path,
            "label": label,
            "text": "",
            "lines": [],
            "mean_confidence": 0.0,
            "warnings": [],
            "ok": False,
        }
    finally:
        if ocr_path != image_path:
            try:
                Path(ocr_path).unlink(missing_ok=True)
            except Exception:
                pass


def extract_text_from_image(image_path: str) -> str:
    """Backward-compatible helper used by existing pipeline code."""
    return extract_ocr_from_image(image_path).get("text") or ""


def extract_ocr_from_images(
    image_paths: List[str],
    labels: Optional[List[str]] = None,
) -> Tuple[List[Dict[str, Any]], str, List[str]]:
    """
    OCR every image for one product audit.

    Returns (per_image_results, combined_text, warnings).
    """
    labels = labels or []
    results: List[Dict[str, Any]] = []
    parts: List[str] = []
    warnings: List[str] = []

    if not image_paths:
        return results, "", warnings

    for i, path in enumerate(image_paths):
        label = labels[i] if i < len(labels) else ""
        item = extract_ocr_from_image(path, label=label)
        results.append(item)
        header = f"--- Image {i + 1}"
        if label:
            header += f" ({label})"
        header += f": {Path(path).name} ---"
        if item.get("text"):
            parts.append(header + "\n" + item["text"])
        else:
            parts.append(header + "\n(no text extracted)")

    combined = "\n\n".join(parts).strip()
    return results, combined, warnings
