# Verification

Seven automated tests passed using Windows, Python 3.13, Streamlit 1.59.2, installed scikit-learn 1.9.0 and local English Tesseract.

| Area | Observed result |
| --- | --- |
| Fitted artifacts | Both SHA-256 hashes match the previous project. Spam sample produced 64.28% spam probability. Ham sample produced 3.69%. |
| Interpretation | Feature contributions plus the intercept reproduce the fitted decision score. Tests cover rule matching and all three screening labels. |
| Extraction | Real PNG OCR, text-layer PDF, DOCX paragraphs and tables, UTF-8 and UTF-16 TXT. Invalid PDF and empty input were rejected. |
| Upload workflow | A TXT upload object was injected at the uploader boundary. Clicking extraction populated the composer, and the next scan retained the filename. |
| Navigation and theme | AppTest opened each page. It switched themes and preserved the draft, selected scan and history. |
| New interactions | Tested all four sample loaders, preview, invalid sender guidance, draft reset, edit and rescan, comparison and duplicate selection, real dashboard distribution, history filters, reopening and clear/cancel. |
| Export | Generated TXT and read the exported PDF back. Both Streamlit download buttons rendered. |
| Missing resources | Exercised missing fitted model, NLTK and Tesseract handling. |

The package pins scikit-learn 1.6.1 to match the fitted artifacts. Tests used the installed 1.9.0 version, which emitted a serialization-version warning. This was an inference smoke test using an existing Windows environment. A fresh pinned install remains unverified. Two sample predictions do not establish aggregate accuracy.

The environment denied the local socket connection used for browser testing. Visual contrast and responsive rendering, native drag-and-drop, and browser download clicks remain unverified. AppTest executed the Streamlit script and callbacks.

The previously delivered project and the archived original remain recoverable. The package includes the updated app and the original reference source.
## OCR pipeline update

All nine tests passed. A real Tesseract run on a generated three-paragraph screenshot verified extraction of all three paragraphs. The Streamlit test then edited the OCR text, entered a separate subject, and verified the exact argument received by the fitted vectoriser and the two strings rendered under Scanned email. The six-case test checked rule calculations against the exact raw input, confirmed that an ordinary announcement can have model features and zero category matches, and reproduced and verified the fix for an OCR-wrapped phrase.

| Test email | Predicted class | Model spam probability |
| --- | --- | --- |
| Internal Assessment Schedule (test announcement) | Ham | 8.01% |
| Lunch tomorrow | Ham | 3.47% |
| Meeting notes | Ham | 4.72% |
| Prize notification | Spam | 64.13% |
| Claim your prize | Spam | 74.84% |
| Free ringtone offer | Spam | 85.93% |

The actual screenshot behind the reported 18.2% score was unavailable, so its OCR completeness and score were not independently reproduced. The Windows test environment and browser limitations stated above still apply. These six messages are regression cases rather than an accuracy benchmark.

## Mail Buddy edition verification

Ten automated tests passed on Windows. Streamlit AppTest exercised all eight pages in both themes, navigated from a real fitted prediction to Mail Buddy, tested its typed and suggested questions, and checked chat clearing and context minimisation. Tests also covered OCR with edited multi-paragraph input, extraction, fitted contributions, six example predictions, history, comparison, exports and invalid input. Both fitted artifact hashes matched the OCR Fix baseline.

Audit findings addressed include default Streamlit text colours on dark expandable surfaces, history using only the optional subject field, no capitalised-word statistic, corrupted currency literals in the statistics, and reports missing a plain-language model explanation. The darkest tested text/background contrast pair was 5.01:1 for the light palette and 5.99:1 for the dark palette. Those are computed palette ratios, not browser accessibility results.

A live preview was attempted. The browser automation pipe was unavailable and the local HTTP probe was blocked, so actual light/dark screenshots, browser layout review, drag-and-drop, and browser download clicks were not verified. The model smoke tests used installed scikit-learn 1.9.0. Requirements still pin the original serialization version, 1.6.1. No aggregate model performance metrics were added.

## Intelligent Mail Buddy verification

The Windows regression suite passed 12 tests. It routes all ten requested questions against a fitted scan, checks natural-language variants and a short follow-up, verifies missing-sender and missing-body handling, exercises reply templates, and confirms no-context fallback for unsupported topics. Streamlit AppTest exercised automatic latest-scan context, opening a scan quick action, typed messages, draft copy-control markup in both themes, and clearing chat and scan context. Existing OCR, fitted inference, history, comparison, and exports remained covered.

A local Streamlit launch was attempted, but the HTTP health probe was blocked by socket permissions. Live browser clipboard execution, scroll position and visual rendering remain unverified. The automated tests used the installed scikit-learn 1.9.0. The requirements file still specifies the original fitted-artifact version, 1.6.1.

## Theme readability verification

The code preview in the installed Streamlit frontend is identified as stCode. The old stylesheet targeted stCodeBlock and missed its background. The guidance control renders as a link button, and now has anchor-specific styles. Regression tests check that the scanned and transformed text survive both theme selections and that the checklist and download controls remain available. The existing navigation test visits all eight pages in both themes. Tested text and surface token pairs meet a 4.5:1 minimum contrast ratio. Streamlit's local browser connection was blocked by socket permissions and the browser automation pipe was unavailable, so live visual layout, keyboard focus rendering and clipboard execution were not verified.

## Navigation and preview repair verification

All 14 tests passed. An additional test scanned an email, verified that its Results route selected automatically, then opened all eight pages through both navigation controls after each of three mode selections (dark, light, dark). No page-render exceptions occurred. Other tests verified that both result previews contain the full original and transformed strings, theme token contrast, the checklist and exports, OCR, and fitted inference.

The previous preview and link depended on CSS overriding Streamlit-generated DOM. The updated Results markup applies app-owned theme tokens to both foreground and background. The original sidebar callbacks did not fail in AppTest. The fixed-position shortcut was removed as a possible source of click interference, and a second native route to each page was added. The browser automation pipe was unavailable during the attempted live run, so the exact cause of the reported browser-side navigation symptom, rendered pixels and clipboard remain unverified.

## Advanced desk regression

The suite verifies all eight playground scenarios against direct inference using the same fitted pair, explains detected data requests in Mail Buddy, checks the reply regeneration and copy control markup, and runs the full quiz including an incorrect answer and restart. It also checks URL shortener, IP host, user information and mismatched displayed host flags, actual history-derived counts and averages, and opening the new pages in both themes. Existing regression coverage includes all prior pages, the OCR scan path, export generation, and exact scan previews. The original engine and both fitted files are unchanged.

A live Streamlit launch was attempted. The browser automation connection was unavailable, so visual inspection, clipboard execution and actual browser click behavior remain unverified. The automated environment used scikit-learn 1.9.0 and emitted a serialization warning. The installation pin remains 1.6.1.

## Signature release verification

The Advanced ZIP and source folder matched before editing. The baseline suite passed 15 tests. The final suite adds tests for brand assets, every composer sample loader, expanded report fields, and spelling variants in Mail Buddy. Regression tests cover all 13 pages across both themes, all 11 fictional playground scans against direct fitted inference, the entire quiz, archive-integrity and extraction checks, OCR, history, compare, local links, replies, and export. Binary model hashes match Advanced. All code in engine.py before report_sections is byte-identical to the baseline.

The test environment loaded the fitted scikit-learn 1.6.1 artifacts using installed scikit-learn 1.9.0 and emitted a version warning. The installation pin remains 1.6.1. A live launch was attempted but the browser automation connection failed. Desktop and mobile pixels, rendered focus states and clipboard behavior were not verified. AppTest coverage and numerical contrast checks do not constitute browser or accessibility certification.

## Stationery edition verification

The 16-test regression suite covers all 13 pages across both themes, all sample loaders and fitted playground scans, OCR, history, comparison, analytics, the quiz, Mail Buddy and exports. The fitted artifacts, engine, Mail Buddy logic, scenario logic, logo and favicon were verified byte for byte against Signature. Theme tests check text/surface contrast and exact scan preview contents. This is programmatic coverage. The live browser was unavailable, so visual rendering, responsive breakpoints and browser-only actions remain unverified.

## Letterpress checks

The baseline model files, engine, assistant logic and exercise logic were compared byte for byte. Regression coverage includes all navigation destinations in both themes, the Home collage and illustrated cards, section headers, and existing scan, OCR, sample, export, analytics, quiz and comparison workflows. The local browser connection could not be established: the automation pipe was unavailable and the HTTP health probe failed with a socket permission error. Desktop/mobile rendering, screenshots and browser-only interactions therefore remain unverified.

## Refined edition checks

The regression suite exercises sidebar navigation in both themes, Home action routes, the scanner, sample workflows, OCR, scan history, Compare, analytics, Mail Buddy, quiz and export. The local browser automation pipe was unavailable. Responsive CSS and theme contrast checks do not independently verify the rendered mobile crop, visual contrast, or browser-only interactions.
