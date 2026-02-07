from PIL import ImageFont


class SmartWrapper:
    def __init__(self, font_path):
        self.font_path = font_path

    def calculate_optimal_font_size(self, text, box_width, mapped_size):
        """
        Verify the mapped font size fits on one line within box_width.
        If not, shrink from there as a fallback.

        Returns (font_size, fits_on_one_line) tuple.
        """
        current_size = mapped_size
        min_size = 8

        while current_size >= min_size:
            try:
                font = ImageFont.truetype(self.font_path, int(current_size))
                bbox = font.getbbox(text)
                text_width = bbox[2] - bbox[0]

                if text_width <= box_width:
                    return current_size, True

                current_size -= 0.5
            except Exception:
                return min_size, False

        return min_size, False
