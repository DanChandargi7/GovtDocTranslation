from PIL import ImageFont
import statistics


class FontSignatureMapper:
    """
    Implements the Font Signature Mapping approach from:
    Yadav & Ramanathan (2014) - "Automated Layout Preservation in
    Cross Language Translation of Document"

    Computes a one-time scaling ratio between Marathi and English font sizes
    by sampling spans from the document, translating them, and measuring
    what English font size fits in the original Marathi bounding box.
    """

    def __init__(self, font_path, translator):
        self.font_path = font_path
        self.translator = translator
        self.ratio = None

    def calibrate(self, structure, max_samples=20):
        """
        Sample spans from the document, translate them, and compute
        the Marathi-to-English font size ratio via binary search.
        """
        samples = self._collect_samples(structure, max_samples)
        if not samples:
            self.ratio = 0.85  # sensible fallback
            return self.ratio

        # Translate all sample texts in one batch for efficiency
        marathi_texts = [s["text"] for s in samples]
        english_texts = self.translator.translate_batch(marathi_texts)

        ratios = []
        for sample, english_text in zip(samples, english_texts):
            if not english_text.strip():
                continue

            source_size = sample["size"]
            target_width = sample["width"]

            # Binary search for the English font size that fits in the box
            english_size = self._binary_search_size(
                english_text, target_width, source_size
            )

            if english_size and source_size > 0:
                ratios.append(english_size / source_size)

        if ratios:
            self.ratio = statistics.median(ratios)
        else:
            self.ratio = 0.85

        return self.ratio

    def map_font_size(self, source_size):
        """Apply the precomputed ratio to get the English font size."""
        if self.ratio is None:
            raise RuntimeError("Must call calibrate() before map_font_size()")
        return source_size * self.ratio

    def _collect_samples(self, structure, max_samples):
        """Pick diverse text spans from the document for calibration."""
        samples = []
        for page in structure:
            for block in page["blocks"]:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        # Skip very short text (numbers, punctuation)
                        if len(text) < 4:
                            continue
                        x0, _, x1, _ = span["bbox"]
                        width = x1 - x0
                        if width < 10:
                            continue
                        samples.append({
                            "text": text,
                            "size": span["size"],
                            "width": width,
                        })
                        if len(samples) >= max_samples:
                            return samples
        return samples

    def _binary_search_size(self, text, target_width, start_size):
        """
        Binary search for the largest font size where the English text
        fits within target_width on a single line.
        """
        low = 4.0
        high = start_size * 1.5
        best = low

        for _ in range(20):
            mid = (low + high) / 2
            try:
                font = ImageFont.truetype(self.font_path, int(mid))
                bbox = font.getbbox(text)
                text_width = bbox[2] - bbox[0]
            except Exception:
                high = mid
                continue

            if text_width <= target_width:
                best = mid
                low = mid
            else:
                high = mid

            if high - low < 0.25:
                break

        return best
