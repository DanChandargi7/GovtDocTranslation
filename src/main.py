import os
from ocr_extractor import OCRExtractor
from translator_local import LocalTranslator
from font_mapper import FontSignatureMapper
from wrapper import SmartWrapper

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def generate_final_english_html(pdf_name):
    input_path = os.path.join("data", "input", pdf_name)
    output_html_path = os.path.join("data", "output", "final_translated.html")

    os.makedirs(os.path.dirname(output_html_path), exist_ok=True)

    extractor = OCRExtractor(input_path)
    translator = LocalTranslator()
    wrapper = SmartWrapper(FONT_PATH)

    print("Extracting Marathi text via OCR...")
    structure = extractor.extract_structure()

    # --- Font Signature Mapping (paper: Algorithm 1) ---
    print("Calibrating font signature mapping...")
    mapper = FontSignatureMapper(FONT_PATH, translator)
    ratio = mapper.calibrate(structure)
    print(f"Font ratio (Marathi -> English): {ratio:.3f}")

    html_content = [
        "<html><head><meta charset='utf-8'><style>",
        "* { margin: 0; padding: 0; box-sizing: border-box; }",
        "body { background-color: #f0f0f0; }",
        ".page { position: relative; background: white; margin: 20px auto; overflow: visible; }",
        ".text-box { "
        "   position: absolute; "
        "   line-height: 1.15; "
        "   display: block; "
        "   vertical-align: top; "
        "   overflow: visible; "
        "   word-wrap: break-word; "
        "}",
        "</style></head><body>"
    ]

    print("Translating...")

    vertical_nudge = 1.5

    for page in structure:
        html_content.append(
            f'<div class="page" style="width:{page["width"]}pt; height:{page["height"]}pt;">'
        )

        for block in page["blocks"]:
            if "lines" not in block:
                continue

            # Collect all lines with their layout info
            block_lines = []
            for line in block["lines"]:
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue

                merged_text = " ".join(s["text"].strip() for s in spans)
                x0 = min(s["bbox"][0] for s in spans)
                y0 = min(s["bbox"][1] for s in spans)
                x1 = max(s["bbox"][2] for s in spans)
                y1 = max(s["bbox"][3] for s in spans)

                block_lines.append({
                    "marathi": merged_text,
                    "x0": x0, "y0": y0,
                    "w": x1 - x0, "h": y1 - y0,
                    "max_size": max(s["size"] for s in spans),
                })

            if not block_lines:
                continue

            # Block-level translation for context
            if len(block_lines) == 1:
                english_texts = translator.translate_batch([block_lines[0]["marathi"]])
            else:
                # Merge all lines into one paragraph for full context
                paragraph = " ".join(bl["marathi"] for bl in block_lines)
                english_paragraph = translator.translate_batch([paragraph])[0]

                # For short blocks (headers/titles), keep on one line
                # to avoid awkward splits like "Government of" / "Maharashtra"
                total_marathi_chars = sum(len(bl["marathi"]) for bl in block_lines)

                if total_marathi_chars <= 30:
                    # Short text fits on one line — put all on first, rest empty
                    english_texts = [english_paragraph] + [""] * (len(block_lines) - 1)
                else:
                    # Split back proportionally by original character counts
                    char_counts = [len(bl["marathi"]) for bl in block_lines]
                    total_chars = sum(char_counts)
                    english_words = english_paragraph.split()

                    english_texts = []
                    word_idx = 0
                    for i, bl in enumerate(block_lines):
                        if i == len(block_lines) - 1:
                            # Last line gets all remaining words
                            line_words = english_words[word_idx:]
                        else:
                            proportion = char_counts[i] / total_chars
                            num_words = max(1, round(proportion * len(english_words)))
                            line_words = english_words[word_idx:word_idx + num_words]
                            word_idx += num_words

                        english_texts.append(" ".join(line_words) if line_words else "")

            # Compute font sizes per line
            line_data = []
            for bl, english_text in zip(block_lines, english_texts):
                mapped_size = mapper.map_font_size(bl["max_size"])
                optimized_size, fits = wrapper.calculate_optimal_font_size(
                    english_text, bl["w"], mapped_size
                )

                line_data.append({
                    "text": english_text,
                    "x0": bl["x0"], "y0": bl["y0"],
                    "w": bl["w"], "h": bl["h"],
                    "size": optimized_size, "fits": fits,
                })

            if not line_data:
                continue

            # Uniform font size across the block for consistency
            block_font_size = min(ld["size"] for ld in line_data)

            # Second pass: emit HTML
            for ld in line_data:
                nowrap = "white-space:nowrap; " if ld["fits"] else ""
                style = (
                    f"left:{ld['x0']:.2f}pt; "
                    f"top:{(ld['y0'] + vertical_nudge):.2f}pt; "
                    f"width:{ld['w']:.2f}pt; "
                    f"height:{ld['h']:.2f}pt; "
                    f"font-size:{block_font_size:.2f}pt; "
                    f"font-family:Arial, sans-serif; {nowrap}"
                )

                html_content.append(
                    f'<div class="text-box" style="{style}">{ld["text"]}</div>'
                )

        html_content.append("</div>")

    html_content.append("</body></html>")

    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write("".join(html_content))

    print(f"Done! Output: {output_html_path}")


if __name__ == "__main__":
    generate_final_english_html("input.pdf")
