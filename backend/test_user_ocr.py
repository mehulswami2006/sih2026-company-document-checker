import sys
import logging
logging.basicConfig(level=logging.DEBUG)
from ocr import extract_ocr_from_image

res = extract_ocr_from_image("/Users/mehul/.gemini/antigravity/brain/a821a926-c82d-4599-940e-762650943d00/.user_uploaded/media_1790434981613.jpg", "PAN Card")
print(res)
