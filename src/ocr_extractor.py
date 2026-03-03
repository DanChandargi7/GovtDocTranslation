"""Hybrid text extraction: PyMuPDF layout + Tesseract OCR text.

PyMuPDF gives us perfect layout (bboxes, font sizes, block structure) but
garbled Marathi text due to the broken Sakal Marathi font CMap.

Tesseract gives us correct Marathi text but approximate bounding boxes.

This module combines both: keeps PyMuPDF's exact layout and replaces the
garbled text with Tesseract's clean OCR output via spatial matching.
"""
import fitz  # PyMuPDF
import pytesseract
from PIL import Image, ImageFilter, ImageOps
import io


OCR_DPI = 400
PDF_POINTS_PER_INCH = 72


class OCRExtractor:
    def __init__(self, pdf_path, lang="mar", dpi=OCR_DPI):
        self.pdf_path = pdf_path
        self.lang = lang
        self.dpi = dpi
        self.scale = dpi / PDF_POINTS_PER_INCH  # pt -> pixel conversion

    def extract_structure(self):
        """Extract structure using PyMuPDF layout with Tesseract text.

        Returns the same format as Deconstructor.extract_structure().
        """
        doc = fitz.open(self.pdf_path)
        pages_structure = []

        for page_num, page in enumerate(doc):
            # Get PyMuPDF structure (perfect layout, garbled text)
            data = page.get_text("dict")

            # Render page to image for OCR
            pix = page.get_pixmap(dpi=self.dpi)
            img = Image.open(io.BytesIO(pix.tobytes("png")))

            # Preprocess: grayscale → binarize → sharpen
            # Improves Tesseract accuracy for similar chars (ल/ळ, श/स)
            gray = ImageOps.grayscale(img)
            binary = gray.point(lambda x: 255 if x > 180 else 0)
            processed = binary.filter(ImageFilter.SHARPEN)

            # Get all Tesseract words with pixel positions
            ocr_data = pytesseract.image_to_data(
                processed, lang=self.lang,
                output_type=pytesseract.Output.DICT,
                config="--psm 3 --oem 1",
            )

            # Build list of OCR words with bbox in PDF points
            ocr_words = []
            inv_scale = PDF_POINTS_PER_INCH / self.dpi  # pixel -> pt
            for i in range(len(ocr_data["text"])):
                text = ocr_data["text"][i].strip()
                if not text:
                    continue
                x0 = ocr_data["left"][i] * inv_scale
                y0 = ocr_data["top"][i] * inv_scale
                w = ocr_data["width"][i] * inv_scale
                h = ocr_data["height"][i] * inv_scale
                ocr_words.append({
                    "text": text,
                    "x0": x0, "y0": y0,
                    "x1": x0 + w, "y1": y0 + h,
                    "cx": x0 + w / 2, "cy": y0 + h / 2,
                    "used": False,
                })

            # Replace garbled text in each PyMuPDF line with matching OCR words
            replaced = 0
            total = 0
            for block in data["blocks"]:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line["spans"]:
                        if not span["text"].strip():
                            continue
                        total += 1
                        sx0, sy0, sx1, sy1 = span["bbox"]
                        # Find OCR words whose center falls within this span's bbox
                        # Use some vertical tolerance for slight misalignment
                        v_tol = (sy1 - sy0) * 0.3
                        matched = []
                        for w in ocr_words:
                            if w["used"]:
                                continue
                            if (sx0 - 2 <= w["cx"] <= sx1 + 2 and
                                    sy0 - v_tol <= w["cy"] <= sy1 + v_tol):
                                matched.append(w)
                        if matched:
                            # Sort by x position (left to right)
                            matched.sort(key=lambda w: w["cx"])
                            span["text"] = " ".join(w["text"] for w in matched)
                            for w in matched:
                                w["used"] = True
                            replaced += 1

            print(f"  Page {page_num + 1}: replaced {replaced}/{total} spans with OCR text")

            pages_structure.append({
                "width": data["width"],
                "height": data["height"],
                "blocks": data["blocks"],
            })

        doc.close()
        return pages_structure
