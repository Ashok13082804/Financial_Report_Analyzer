"""
ocr_pipeline.py
Simple OCR wrapper. Attempts to use pytesseract if available, otherwise returns a stub.
"""
from PIL import Image
from pathlib import Path
import json

def _run_pytesseract(image_path):
    try:
        import pytesseract
    except Exception as e:
        raise RuntimeError("pytesseract not installed") from e
    img = Image.open(image_path)
    text = pytesseract.image_to_string(img)
    return text

def run_ocr_on_images(image_paths):
    results = {}
    for p in image_paths:
        try:
            text = _run_pytesseract(p)
            results[p] = {"ocr_text": text.strip(), "method": "pytesseract"}
        except Exception:
            # Fallback stub - for the assignment this demonstrates behavior without external deps.
            results[p] = {"ocr_text": f"<OCR stub for {Path(p).name}>", "method": "stub"}
    return results
