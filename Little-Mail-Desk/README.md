# Little Mail Desk

**Your mail, mindfully.** A local Streamlit application for reviewing submitted email text, documents and screenshots. This folder contains the current **Refined Letterpress** working version, with a plum, blush-pink, cream and sage interface. It is a separate application folder inside the existing TRCS102 training-diary repository.

## Daily training diary

The existing daily diary stays in its original location in this repository. This project folder does not replace the repository README, daily entries, `Daily-Diary/` folder (if present), or commit history.

[Open the existing TRCS102 daily training diary](https://github.com/varnikasharda17/TRCS-102-Daily-Diary-/)

[Week 1](../WEEK1.md) · [Week 2](../WEEK2.md) · [Week 3](../WEEK3.md) · [Week 4](../WEEK4.md)

The trailing hyphen is part of the genuine repository name.

## Features

- Thirteen destinations: Home, Scan Email, Results, AI Insights, Scan History, Compare, Analytics, Mail Buddy, Playground, Quiz, Safety Centre, Learning Centre and About.
- Optional sender reference, optional subject and editable message body. Only subject and body enter the model.
- Pasted text and uploads: TXT, PDF, DOCX, PNG, JPG/JPEG and WEBP, up to 12 MB. Extraction replaces the body so it can be reviewed and edited before scanning.
- Fitted TF-IDF and Logistic Regression inference, class probabilities and a separate screening label and review priority.
- AI Insights shows each active TF-IDF feature multiplied by its learned coefficient. Positive contributions increase spam log-odds; negative contributions decrease them. The intercept plus all contributions gives the decision score.
- Separate wording indicators and local URL structure checks. These do not change the fitted model probability.
- Reopen session reviews, compare two scans and view analytics calculated from session history.
- Download TXT and PDF review reports.
- Mail Buddy uses local intent rules and editable reply templates. It has no external LLM dependency and does not send email.
- Fictional Playground scenarios, a scored quiz and practical safety/learning material.
- Light and dark themes with the genuine local stationery artwork.

## Prediction labels and limits

The classifier has two learned classes: **0 = Ham** and **1 = Spam**. A Ham result with wording cues can receive a **Suspicious** screening label and **Medium** review priority. The interface wording `Safe (Ham model class)` describes the Ham class, not authenticated safety. Educational scenario categories are answer keys and do not control prediction.

The app cannot authenticate senders or guarantee that messages, links or attachments are safe. URL checks inspect text structure only; they do not fetch websites, resolve redirects or check reputation. State lives in the active Streamlit session, with no persistent review database.

## Technology and dependencies

| Component | Purpose |
| --- | --- |
| Python and Streamlit | Application, navigation, forms and session state |
| NLTK | Tokenisation, English stop words and Porter stemming |
| scikit-learn 1.6.1 and joblib | Load and apply the fitted vectoriser and classifier |
| Pillow and pytesseract | Image preparation and English Tesseract OCR |
| PyPDF2 | Existing PDF text-layer extraction |
| python-docx | DOCX paragraphs and table cells |
| fpdf2 | PDF review generation |

All non-standard Python imports are represented in `requirements.txt`. Modules such as `pathlib`, `unittest`, `html`, `dataclasses` and `urllib` belong to Python's standard library. Local imports resolve to the included Python files. The Python wrapper `pytesseract` requires a separately installed Tesseract executable for image OCR.

The prepared copy was checked using the existing Windows environment with Python **3.13.5**, Streamlit **1.67.0** and scikit-learn **1.6.1**. This is not a fresh-install verification or a fully locked dependency environment. The existing requirements are preserved, including `streamlit>=1.59.2,<2` and the scikit-learn serialization-version pin.

## Installation and execution

Clone the existing repository, then work inside this folder:

```powershell
git clone https://github.com/varnikasharda17/TRCS-102-Daily-Diary-.git
cd TRCS-102-Daily-Diary-
cd Little-Mail-Desk
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m nltk.downloader punkt punkt_tab stopwords
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address printed by Streamlit. On later runs, use the last command from the same app folder. Run from `Little-Mail-Desk/` so Streamlit reads the included `.streamlit/config.toml`.

### Linux / macOS

```bash
cd TRCS-102-Daily-Diary-/Little-Mail-Desk
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m nltk.downloader punkt punkt_tab stopwords
.venv/bin/python -m streamlit run app.py
```

These commands describe setup; this package was checked on Windows, not independently on Linux or macOS. Internet access is needed to install packages and download the NLTK resources. Keep those resources outside Git rather than committing a local environment.

### Image OCR setup

Install Tesseract with English language data and make `tesseract --version` available on PATH. On Windows, the app also checks standard `C:\Program Files\Tesseract-OCR\tesseract.exe` locations. For a custom location, set:

```powershell
$env:TESSERACT_CMD = 'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

On Debian/Ubuntu, the system package is `tesseract-ocr` (with English data installed). `packages.txt` records that system dependency for hosts that support this file. It does not install Tesseract on a local Windows machine. Pasted text, TXT, PDF and DOCX do not require the executable.

Images use English OCR, EXIF orientation correction, a 25-megapixel limit and a 30-second timeout. **PDF processing reads the existing text layer only. It does not automatically OCR scanned/image-only PDFs.** Provide page screenshots for those. PDF input is limited to 80 pages and encrypted PDFs are rejected. DOCX extraction includes paragraphs and table cells. TXT supports UTF-8 BOM handling, UTF-16 with a BOM and a cp1252 fallback. The message-body limit is 100,000 characters.

## Required fitted models

Both required files are included and must remain at these paths:

```text
models/spam_model.pkl
models/tfidf_vectorizer.pkl
```

They are present and load for fitted inference. `engine.load_model()` validates classes `[0, 1]` and checks the feature dimension against the fitted vocabulary. Do not substitute random model files. Joblib/pickle files must come from a trusted source because loading them can execute code.

Available inference does not establish reproducibility of original training. The original labelled dataset, split, training run and independent evaluation are not supplied. No new accuracy benchmark is claimed. See `VERIFICATION.md` and `FILE_MANIFEST.sha256` for package checks and model hashes.

## Preprocessing and inference

1. Assemble non-empty subject and body with a newline.
2. Lowercase the text.
3. Remove digits and ASCII punctuation.
4. Tokenise with NLTK.
5. Remove English stop words.
6. Apply Porter stemming.
7. Transform using the included fitted TF-IDF vectoriser.
8. Apply the fitted Logistic Regression model and calculate contributions separately from heuristic indicators.

The fitted vectoriser has 7,000 vocabulary entries, unigram/bigram features, minimum document frequency 2, smoothed IDF and L2 normalisation. The classifier uses liblinear, L2 regularisation and C = 2. These describe loaded artefacts, not a newly reproduced training experiment.

## Project files

```text
Little-Mail-Desk/
  app.py                 # Streamlit entry point and thirteen destinations
  engine.py              # Extraction, preprocessing, inference and reports
  presentation.py        # Shared labels, rendering helpers and theme tokens
  theme.css              # Current stylesheet
  stationery.py          # Postal illustrations and heading marks
  design_assets.py       # Optional wallpaper/favicon regeneration utility
  desk_features.py       # Scenarios, URL structure and session analytics
  buddy.py               # Local assistant and editable reply templates
  models/                # Both required fitted files
  .streamlit/config.toml # Upload, telemetry and initial theme settings
  logo.svg
  favicon.png
  stationery-collage.jpg
  wallpaper-ivory.png
  wallpaper-plum.png
  requirements.txt
  packages.txt
  test_app.py
  TESTING.md              # Original historical verification narrative
  VERIFICATION.md         # Current packaging checks and limitations
  FILE_MANIFEST.sha256
  .gitignore
  README.md
```

`design_assets.py` is optional; the ready-to-use assets are already included. Do not run it merely to launch the app. The old `original/app.py` archive, virtual environment, bytecode, temporary files, generated reports and credentials are excluded; no current runtime module relies on that archive.

## Tests and validation status

From the application folder:

```powershell
.\.venv\Scripts\python.exe -m unittest test_app -v
```

This starts the supplied full regression suite; it is not a claim that all tests passed during packaging. Some tests use Streamlit AppTest and Windows fonts such as `arial.ttf`. See `VERIFICATION.md` for the exact checks executed for this copy. `TESTING.md` is retained as historical project documentation; its earlier environment descriptions and accumulated pass counts are not a current full-suite result. Broader UI regression and browser-only actions remain incompletely verified. Example outputs are demonstrations, not accuracy measurements.

## Troubleshooting

- Missing model error: restore both original files under `models/`.
- NLTK `LookupError`: rerun the downloader command in the same Python environment and ensure its data directory is accessible.
- OCR unavailable: check Tesseract installation, English language data, PATH or `TESSERACT_CMD`.
- Empty scanned PDF: provide readable page screenshots; there is no automatic PDF OCR.
- Version warning: use `scikit-learn==1.6.1` as specified, with the supplied matching artefacts.
- Import failure: install requirements with the same Python executable used for Streamlit.

## Training context

This is an educational project and does not claim production security certification. No dataset, deployment credential or external-service API key is required for the supplied local inference workflow.
