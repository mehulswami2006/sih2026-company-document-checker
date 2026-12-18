import sys
import os
import traceback
from PIL import Image
import pytesseract

try:
    print(pytesseract.get_tesseract_version())
    img = Image.new('RGB', (100, 30), color = (73, 109, 137))
    print(pytesseract.image_to_string(img))
    print("Success")
except Exception as e:
    traceback.print_exc()
