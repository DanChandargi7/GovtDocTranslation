from PIL import ImageFont, ImageDraw, Image

class SmartWrapper:
    def __init__(self, font_path):
        self.font_path = font_path

    def calculate_optimal_font_size(self, text, box_width, box_height, original_size):
        # We start at the original size and shrink if needed
        current_size = original_size
        min_size = 6  # Don't go below 6pt for readability
        
        # Add a tiny buffer for vertical descenders (letters like g, p, y)
        buffer_height = box_height * 0.95 

        while current_size >= min_size:
            try:
                font = ImageFont.truetype(self.font_path, int(current_size))
                
                # Create a dummy image for measurement
                canvas = Image.new('RGB', (1, 1))
                draw = ImageDraw.Draw(canvas)
                
                # Measure how the text wraps within the width
                # multiline_textbbox is key for English sentences
                bbox = draw.multiline_textbbox((0, 0), text, font=font, width=box_width)
                
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]

                # If the height fits within our buffered box height, we are done
                if text_height <= buffer_height:
                    return current_size
                    
                current_size -= 0.5 # Reduce size in small steps for precision
            except:
                return min_size
                
        return min_size