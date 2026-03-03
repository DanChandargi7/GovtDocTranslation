"""Quick test: Tesseract OCR on first page of input PDF."""
import fitz  # PyMuPDF - for rendering PDF to image
import pytesseract
from PIL import Image
import io

pdf_path = "data/input/input.pdf"
doc = fitz.open(pdf_path)
page = doc[0]

# Render page at 300 DPI for good OCR quality
pix = page.get_pixmap(dpi=300)
img = Image.open(io.BytesIO(pix.tobytes("png")))

# OCR with Marathi language
print("=== Tesseract OCR (Marathi) ===")
text = pytesseract.image_to_string(img, lang="mar")
print(text[:2000])

print("\n\n=== PyMuPDF text extraction (for comparison) ===")
print(page.get_text()[:2000])
