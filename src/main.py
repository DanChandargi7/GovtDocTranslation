import os
from deconstructor import Deconstructor
from translator_local import LocalTranslator
from font_mapper import FontSignatureMapper
from wrapper import SmartWrapper

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def generate_final_english_html(pdf_name):
    input_path = os.path.join("data", "input", pdf_name)
    output_html_path = os.path.join("data", "output", "final_translated.html")

    os.makedirs(os.path.dirname(output_html_path), exist_ok=True)

    deconstructor = Deconstructor(input_path)
    translator = LocalTranslator()
    wrapper = SmartWrapper(FONT_PATH)

    print("Extracting Marathi layout...")
    structure = deconstructor.extract_structure()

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

            # First pass: translate all lines, compute font sizes
            line_data = []
            for line in block["lines"]:
                # Merge spans per line for context-aware translation
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue

                merged_text = " ".join(s["text"].strip() for s in spans)
                english_text = translator.translate_batch([merged_text])[0]

                x0 = min(s["bbox"][0] for s in spans)
                y0 = min(s["bbox"][1] for s in spans)
                x1 = max(s["bbox"][2] for s in spans)
                y1 = max(s["bbox"][3] for s in spans)
                w, h = x1 - x0, y1 - y0

                # Apply font signature mapping instead of brute-force shrink
                max_span_size = max(s["size"] for s in spans)
                mapped_size = mapper.map_font_size(max_span_size)

                # Verify fit with fallback shrink if needed
                optimized_size, fits = wrapper.calculate_optimal_font_size(
                    english_text, w, mapped_size
                )

                line_data.append({
                    "text": english_text,
                    "x0": x0, "y0": y0, "w": w, "h": h,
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
