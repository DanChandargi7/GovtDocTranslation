import os
from deconstructor import Deconstructor
from translator_local import LocalTranslator
from wrapper import SmartWrapper

def generate_final_english_html(pdf_name):
    input_path = os.path.join("data", "input", pdf_name)
    output_html_path = os.path.join("data", "output", "final_translated.html")
    
    os.makedirs(os.path.dirname(output_html_path), exist_ok=True)
    
    deconstructor = Deconstructor(input_path)
    translator = LocalTranslator()
    wrapper = SmartWrapper("C:/Windows/Fonts/arial.ttf") 

    print("🔍 Extracting Marathi layout...")
    structure = deconstructor.extract_structure()

    html_content = [
        "<html><head><meta charset='utf-8'><style>",
        "* { margin: 0; padding: 0; box-sizing: border-box; }", 
        "body { background-color: #f0f0f0; }",
        ".page { position: relative; background: white; margin: 20px auto; overflow: hidden; }",
        ".text-box { "
        "   position: absolute; "
        "   line-height: 0.9; "        # Tighter line height prevents upward drift
        "   display: block; "          # Block display is more stable for absolute positioning
        "   vertical-align: top; "     # Pins text to the top of the div
        "   white-space: nowrap; "     # Prevents accidental wrapping that causes 'tilt'
        "   overflow: visible; "       # Let text breath horizontally if needed
        "}",
        "</style></head><body>"
    ]

    print("🚀 Translating with tilt-correction...")
    
    # Standard nudge for Marathi-to-English baseline transition
    vertical_nudge = 1.5 

    for page in structure:
        html_content.append(f'<div class="page" style="width:{page["width"]}pt; height:{page["height"]}pt;">')
        
        for block in page["blocks"]:
            if "lines" in block:
                for line in block["lines"]:
                    for span in line["spans"]:
                        marathi_text = span["text"].strip()
                        if not marathi_text: continue

                        english_text = translator.translate_batch([marathi_text])[0]
                        
                        x0, y0, x1, y1 = span["bbox"]
                        w, h = x1 - x0, y1 - y0
                        
                        optimized_size = wrapper.calculate_optimal_font_size(
                            english_text, w, h, span["size"]
                        )

                        # Using absolute precision to stop the 'staircase' effect
                        style = (
                            f"left:{x0:.2f}pt; "
                            f"top:{(y0 + vertical_nudge):.2f}pt; " 
                            f"width:{w:.2f}pt; "
                            f"height:{h:.2f}pt; "
                            f"font-size:{optimized_size:.2f}pt; "
                            f"font-family:Arial, sans-serif;"
                        )
                        
                        html_content.append(
                            f'<div class="text-box" style="{style}">{english_text}</div>'
                        )
        
        html_content.append("</div>")
    
    html_content.append("</body></html>")

    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write("".join(html_content))

    print(f"✅ Tilt corrected! Review the output here: {output_html_path}")

if __name__ == "__main__":
    generate_final_english_html("input.pdf")