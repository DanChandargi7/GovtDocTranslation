import fitz  # PyMuPDF

class Deconstructor:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def extract_structure(self):
        """Extracts text spans with bboxes, fonts, and sizes."""
        doc = fitz.open(self.pdf_path)
        pages_structure = []
        
        for page in doc:
            # 'dict' format provides absolute positioning data
            data = page.get_text("dict")
            pages_structure.append({
                "width": data["width"],
                "height": data["height"],
                "blocks": data["blocks"]
            })
        doc.close()
        return pages_structure

    def generate_test_html(self, structure, output_path):
        """Creates an HTML file where each text span is an absolute-positioned div."""
        html_content = [
            "<html><head><style>",
            ".page { position: relative; border: 1px solid #ccc; margin-bottom: 20px; background: #fff; }",
            ".text-box { position: absolute; border: 0.5px solid rgba(255,0,0,0.3); line-height: 1.2; white-space: nowrap; }",
            "</style></head><body>"
        ]

        for i, page in enumerate(structure):
            html_content.append(f'<div class="page" style="width:{page["width"]}pt; height:{page["height"]}pt;">')
            
            for block in page["blocks"]:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            # Extract coordinates
                            x0, y0, x1, y1 = span["bbox"]
                            width = x1 - x0
                            height = y1 - y0
                            
                            # Add to HTML
                            style = (f"left:{x0}pt; top:{y0}pt; width:{width}pt; height:{height}pt; "
                                     f"font-size:{span['size']}pt; font-family:sans-serif;")
                            
                            html_content.append(
                                f'<div class="text-box" style="{style}">{span["text"]}</div>'
                            )
            html_content.append("</div>")

        html_content.append("</body></html>")
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("".join(html_content))