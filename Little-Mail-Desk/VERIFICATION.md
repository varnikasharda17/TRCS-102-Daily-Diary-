# Package verification — 30 November 2026

## Source and scope

Prepared from `Little_Mail_Desk_Letterpress_Refined/Little_Mail_Desk`, the supplied current working version. The eight Python source/test files, stylesheet, five visual assets, requirements, system-package list, Streamlit configuration, historical TESTING.md and both fitted model files match their originals byte for byte. README.md is newly expanded; .gitignore, this verification record and the file manifest are new. No application logic or model output was changed.

No repository files were edited or uploaded. No diary entries, root README, Daily-Diary folder or commit history were touched. The archive contains only the new app folder and a separate upload guide.

## Checks executed on the prepared copy

- All eight Python files parsed and compiled successfully, without writing bytecode into the release.
- All third-party import roots resolve in the existing environment; runtime helper modules and the supplied test module import successfully. app.py was statically checked; importing it as a plain module is not a substitute for launching Streamlit.
- `python -m pip check`: no broken requirements found in the existing environment.
- Both fitted files load; class mapping and model/vectoriser feature dimensions match, with 7,000 vocabulary entries.
- Six selected unittest checks passed, zero failures, zero skips: `test_model_and_exports`, `test_inputs`, `test_ocr`, `test_missing_resources`, `test_six_messages_and_wrapped_indicators`, `test_screening_labels_and_reader`.
- The OCR check used the real installed Tesseract executable. Export checks generated and read PDF content. These are focused checks, not an aggregate accuracy evaluation.
- Prepared text files were checked for common GitHub token, AWS access-key, API-key and private-key patterns; none were found. Only explicitly selected project files are packaged. Local secrets/configuration outside the allowlist were not copied.
- Every retained original file was compared by SHA-256. A final manifest covers all release files except the manifest itself.

Environment: Windows, Python 3.13.5, Streamlit 1.67.0, scikit-learn 1.6.1. The source requirements are unchanged. A fresh dependency installation was not performed. The original full AppTest/browser regression suite was not rerun during packaging. TESTING.md contains historical statements and should not be read as a new full-suite pass. Visual/browser/mobile behavior, clipboard actions and independently reproduced original training remain outside this verification.

## Fitted artefacts

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `models/spam_model.pkl` | 56,875 | `0dfb9dba41eb25c42f06fcbd6e5e8afde767a750f698b233b66d7b76775b6dcb` |
| `models/tfidf_vectorizer.pkl` | 269,544 | `45efc2e52d8665738495c7a5404e59e2b979f09bd8584ea14a045cf13e487f21` |

## Inclusion and exclusions

Included: current runtime and UI modules, optional design helper, supplied test suite and historical testing documentation, every referenced current visual asset, both fitted models, requirements.txt, packages.txt and the non-secret .streamlit/config.toml.

Excluded: .venv, __pycache__, archived original/app.py, old generated outputs and temporary files. The archived original is not imported by the current runtime or tests. NLTK resources and the Tesseract executable are external prerequisites documented in README.md; they are not silently bundled or assumed to come from pip alone. No original training dataset or reproducible training script was present to include.

All files are below 1 MiB, including both fitted models. Git LFS is unnecessary for this package. See the manifest for exact release sizes/hashes and the upload guide for the official GitHub file-limit reference.
