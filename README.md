# Financial Report Analysis — AI-Powered Financial Image Scans

This repository is a ready-to-submit project template for the "Financial Report Analysis" assignment.

## What is included
- `main.py` — entry point demonstrating the pipeline
- `src/ocr_pipeline.py` — OCR wrapper (uses pytesseract if installed; otherwise a stub)
- `src/chart_analysis.py` — placeholder chart analysis module
- `images/` — example images (one text-based, one sample bar chart)
- `output/sample_summary.json` — sample JSON output
- `requirements.txt` — suggested Python packages
- `financial_report_project.zip` — this zip (if created)

## How to Run the Platform (Web Dashboard)

Follow these steps to launch the AI Financial Report Analysis Platform web interface:

### 1. Set Up Virtual Environment

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**On Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate
```

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Web Server

```bash
python app.py
```

Open your browser and navigate to `http://127.0.0.1:5050` to interact with the modern enterprise-grade financial dashboard.

### 4. Run original CLI Scan (Optional)

To run the lightweight static image parser script:
```bash
python main.py
```


## Notes for grading / extension ideas
- Replace the `ocr_pipeline.run_ocr_on_images` stub with a model-backed OCR (pytesseract or cloud OCR).
- Implement chart detection via image segmentation (OpenCV) and numerical extraction from axis using OCR.
- Add financial ratio calculators and time-series trend analyzers.
- Use an LLM (with carefully designed prompts) to convert extracted numbers into human-friendly financial insights.

## File organization (what to submit)
Zip the project root (not the entire `/mnt/data`), so your ZIP contains:
- main.py
- src/
- images/
- output/
- README.md
- requirements.txt

Good luck — ask me if you want me to expand any file (automated chart parsing, example Jupyter notebook, or a more advanced summarizer).
