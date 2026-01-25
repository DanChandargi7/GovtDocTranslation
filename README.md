# Marathi-to-English PDF Translator

A Python-based tool that translates Marathi government PDFs to English while preserving the original layout, stamps, and formatting using Google Gemini 2.5 Flash and PyMuPDF.

## Features

- 🌐 **Multimodal Translation**: Uses Gemini 2.5 Flash to translate Marathi text from 300 DPI page images
- 📄 **Layout Preservation**: Maintains original PDF layout, stamps, watermarks, and formatting
- ✏️ **Soft Redaction**: White-out Marathi text while preserving background elements
- 🔤 **Dynamic Font Scaling**: Automatically scales English text (6pt-12pt) to fit original bounding boxes
- ⏱️ **Rate Limiting**: Built-in 15 RPM throttling for Gemini API free tier
- 🎯 **Structured Output**: Parses bounding boxes and translations from Gemini's JSON responses

## Project Structure

```
GovtDocsTranslator/
├── src/
│   ├── api_handler.py      # Gemini API integration with rate limiting
│   ├── pdf_engine.py       # PDF manipulation and text overlay
│   └── main.py             # Main orchestrator
├── data/
│   ├── input/              # Place input PDFs here
│   ├── intermediate/       # 300 DPI page images (for debugging)
│   └── output/             # Translated PDFs
├── assets/
│   └── fonts/              # Custom fonts (optional)
├── requirements.txt        # Python dependencies
├── .env.template           # Environment variable template
└── .env                    # Your API key (create from template)
```

## Setup

1. **Install Dependencies**
   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Configure API Key**
   ```bash
   # Copy the template
   cp .env.template .env
   
   # Edit .env and add your Gemini API key
   GEMINI_API_KEY=your_actual_api_key_here
   ```

   Get your API key from [Google AI Studio](https://makersuite.google.com/app/apikey)

3. **Add Input PDF**
   ```bash
   # Place your Marathi PDF in data/input/
   cp your_document.pdf data/input/
   ```

## Usage

### Basic Usage

Process the first PDF found in `data/input/`:

```bash
python src/main.py
```

### Advanced Usage

Specify input and output paths:

```bash
python src/main.py --input path/to/input.pdf --output path/to/output.pdf
```

Adjust DPI (higher = better quality, slower processing):

```bash
python src/main.py --dpi 400
```

Override API key from command line:

```bash
python src/main.py --api-key YOUR_API_KEY
```

## How It Works

1. **Page Conversion**: Each PDF page is converted to a 300 DPI image to bypass Marathi legacy font rendering issues
2. **API Translation**: The image is sent to Gemini 2.5 Flash with a structured prompt requesting JSON output with bounding boxes and translations
3. **Soft Redaction**: White rectangles are drawn over Marathi text regions based on bounding box coordinates
4. **Text Overlay**: English translations are overlaid with dynamic font scaling (12pt → 6pt) until text fits
5. **PDF Assembly**: Processed pages are saved as the final translated PDF

## Rate Limiting

The free tier of Gemini API has a 15 RPM (requests per minute) limit. The tool automatically throttles requests:

- ✅ Processes up to 15 pages per minute
- ⏳ Automatically waits when limit is reached
- 📊 Shows progress and wait times in console

## Troubleshooting

### "GEMINI_API_KEY not found"
- Ensure `.env` file exists and contains `GEMINI_API_KEY=your_key`
- Or use `--api-key` argument

### "No PDF files found in data/input"
- Place a PDF file in `data/input/` directory
- Or use `--input` argument to specify path

### "429 RESOURCE_EXHAUSTED" or "Quota exceeded"

This error means you've hit your API quota limit. Solutions:

**1. Wait for quota reset**
- Free tier quotas reset daily
- The error message shows retry time (e.g., "Please retry in 32s")
- Check your usage at [Google AI Studio](https://aistudio.google.com/app/apikey)

**2. Check model availability**
- The project now uses `gemini-1.5-flash` (stable model with better free-tier support)
- Experimental models like `gemini-2.0-flash-exp` may have limited free-tier access
- If issues persist, you can manually change the model in `src/api_handler.py`:
  ```python
  self.model_id = 'gemini-1.5-flash'  # or 'gemini-1.5-pro'
  ```

**3. Upgrade your plan**
- Free tier: 15 requests/minute, limited daily quota
- Paid tier: Higher limits and more models
- Visit [Google AI Pricing](https://ai.google.dev/pricing) for details

**4. Use a different API key**
- Create a new project in [Google AI Studio](https://aistudio.google.com/)
- Generate a new API key
- Update your `.env` file

### Text doesn't fit in boxes
- The tool scales down to 6pt minimum
- For very long translations, consider editing the PDF manually
- Or adjust `min_font_size` in `pdf_engine.py`

### API rate limit errors (15 RPM)
- The tool has built-in rate limiting
- Processing pauses automatically when limit is reached
- For large documents, expect ~4 pages per minute on free tier

## Technical Details

- **Coordinate Scaling**: Images are 300 DPI, PDFs use 72 DPI (points). The tool automatically scales coordinates by factor of 72/300
- **Font**: Uses Helvetica (`helv`) for clean, readable English text
- **Redaction Method**: Draws white rectangles with `overlay=True` to preserve underlying PDF layers
- **JSON Parsing**: Handles both raw JSON and markdown-wrapped responses from Gemini

## License

This project is provided as-is for government document translation purposes.
