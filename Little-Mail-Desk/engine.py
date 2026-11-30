import re, string, shutil, os
from functools import lru_cache

MAX_TEXT = 100_000
MAX_FILE = 12 * 1024 * 1024
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import PorterStemmer
ps = PorterStemmer()

def _locate_tesseract():
    configured = os.environ.get("TESSERACT_CMD")
    if configured and os.path.isfile(configured):
        return configured
    found = shutil.which("tesseract")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        "/usr/bin/tesseract",
        "/usr/local/bin/tesseract",
        "/opt/homebrew/bin/tesseract",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None

SUSPICIOUS_PHRASES = [
    "free", "winner", "win", "urgent", "act now", "limited time", "click here",
    "buy now", "cash", "prize", "credit card", "guarantee", "no obligation",
    "risk-free", "congratulations", "claim now", "offer expires", "earn money",
    "work from home", "lottery", "loan", "verify your account", "bank account",
    "wire transfer", "password", "subscribe now", "you have been selected"
]

PRIZE_WORDS = ["prize", "winner", "congratulations", "claim now", "you have been selected", "lottery"]

URGENCY_WORDS = ["urgent", "act now", "limited time", "offer expires", "hurry", "immediately"]

PROMO_WORDS = ["free", "win", "cash", "earn money", "work from home", "guarantee", "no obligation", "risk-free"]

PHISHING_WORDS = ["verify your account", "bank account", "wire transfer", "password", "login",
                   "account suspended", "confirm your identity", "update your payment", "click here"]

MALWARE_WORDS = ["attachment", "download now", ".exe", ".zip", "enable macros", "open the attachment"]

ATTACHMENT_WORDS = ["attached file", "see attachment", "open attachment", "invoice attached", ".zip", ".exe", ".scr"]

SOCIAL_WORDS = ["urgent", "verify", "account will be", "act immediately", "you have been selected",
                "confirm now", "final notice", "act now"]

THREAT_CATEGORY_DEFS = [
    ("Promotional", PROMO_WORDS),
    ("Phishing", PHISHING_WORDS),
    ("Malware", MALWARE_WORDS),
    ("Attachment Risk", ATTACHMENT_WORDS),
    ("Social Engineering", SOCIAL_WORDS),
]

SAFE_WORDS = [
    "thank you", "thanks", "regards", "best regards", "kind regards", "sincerely",
    "meeting", "schedule", "please find attached", "looking forward", "let me know",
    "please review", "follow up", "appreciate", "have a great day"
]

GREETING_PATTERN = r'^\s*(hi|hello|hey|dear|greetings)\b'

SIGNATURE_WORDS = ["regards", "sincerely", "best,", "best regards", "kind regards",
                    "thanks,", "cheers", "sent from my iphone", "sent from my phone"]

ATTACHMENT_WORDS_STRUCT = ["attachment", "attached", "see attached", "find attached", "enclosed"]

BUTTON_PHRASES = ["click here", "buy now", "claim now", "verify your account",
                    "subscribe now", "download now", "click below", "act now", "shop now"]

@lru_cache(maxsize=1)
def english_stopwords():
    return frozenset(stopwords.words("english"))


def phrase_found(phrase, text):
    prefix = "" if phrase.startswith(".") else r"(?<!\w)"
    pattern = r"\s+".join(re.escape(word) for word in phrase.split())
    return bool(re.search(prefix + pattern + r"(?!\w)", text))


def preprocess_text(text):
    text = text.lower()
    text = re.sub(r'\d+', '', text)
    text = text.translate(str.maketrans('', '', string.punctuation))
    words = word_tokenize(text)
    words = [word for word in words if word not in english_stopwords()]
    words = [ps.stem(word) for word in words]
    return " ".join(words)

def find_suspicious_phrases(raw_text):
    lowered = raw_text.lower()
    return [phrase for phrase in SUSPICIOUS_PHRASES if phrase_found(phrase, lowered)]

def get_severity(is_spam, spam_score):
    if not is_spam:
        if spam_score < 15:
            return "safe", "SAFE"
        else:
            return "suspicious", "SUSPICIOUS"
    else:
        if spam_score >= 95:
            return "critical", "CRITICAL"
        elif spam_score >= 80:
            return "high", "HIGH RISK"
        elif spam_score >= 60:
            return "medium", "MEDIUM RISK"
        else:
            return "suspicious", "SUSPICIOUS"

def compute_reasoning_signals(raw_text):
    """Quick-scan heuristic flags — a supporting overview, not the model's
    literal decision path (the classifier itself works on TF-IDF weights,
    not these rules)."""
    lowered = raw_text.lower()
    signals = []
    if any(phrase_found(w, lowered) for w in PRIZE_WORDS):
        signals.append("Prize-related language")
    if any(phrase_found(w, lowered) for w in URGENCY_WORDS):
        signals.append("Urgency detected")
    if any(phrase_found(w, lowered) for w in PROMO_WORDS):
        signals.append("Promotional wording")
    if any(phrase_found(p, lowered) for p in BUTTON_PHRASES):
        signals.append("Call-to-action")
    if any(phrase_found(w, lowered) for w in ["subscribe", "offer", "deal", "discount", "exclusive", "sale", "shop now"]):
        signals.append("Marketing vocabulary")
    if raw_text.count("!") >= 2:
        signals.append("Multiple exclamation marks detected")
    if re.search(r'https?://|www\.', raw_text):
        signals.append("Contains an external link")
    if re.search(r'\b[A-Z]{4,}\b', raw_text):
        signals.append("Uses excessive capitalization")
    return signals

def compute_threat_categories(raw_text):
    lowered = raw_text.lower()
    results = []
    for name, words in THREAT_CATEGORY_DEFS:
        hits = [w for w in words if phrase_found(w, lowered)]
        count = len(hits)
        if count == 0:
            severity, tier_label, tier_emoji = "safe", "Safe", "🟢"
        elif count == 1:
            severity, tier_label, tier_emoji = "suspicious", "Possible", "🟡"
        elif count == 2:
            severity, tier_label, tier_emoji = "medium", "Moderate", "🟠"
        else:
            severity, tier_label, tier_emoji = "high", "High", "🔴"
        results.append({
            "name": name, "detected": count > 0, "count": count, "hits": hits,
            "severity": severity, "tier_label": tier_label, "tier_emoji": tier_emoji,
        })
    return results

def compute_scan_summary(raw_text):
    words = len(raw_text.split())
    characters = len(raw_text)
    paragraphs = len([p for p in re.split(r'\n\s*\n', raw_text) if p.strip()]) or (1 if raw_text.strip() else 0)
    sentences = len([s for s in re.split(r'[.!?]+', raw_text) if s.strip()])
    links = len(re.findall(r'https?://\S+|www\.\S+', raw_text))
    emails_found = len(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', raw_text))
    phones_found = len(re.findall(r'\+?\d[\d\-\s]{7,}\d', raw_text))
    currency_symbols = [c for c in ("$", "\u20ac", "\u00a3", "\u00a5", "\u20b9") if c in raw_text]
    capital_letters = sum(1 for c in raw_text if c.isupper())
    letters_total = sum(1 for c in raw_text if c.isalpha())
    special_characters = sum(1 for c in raw_text if not c.isalnum() and not c.isspace())
    word_list = raw_text.split()
    avg_word_len = (sum(len(w) for w in word_list) / len(word_list)) if word_list else 0.0
    uppercase_pct = (capital_letters / letters_total * 100) if letters_total else 0.0
    reading_seconds = max(1, round(words / 200 * 60))  # ~200 wpm
    reading_time = f"{reading_seconds}s" if reading_seconds < 60 else f"{reading_seconds // 60}m {reading_seconds % 60}s"
    return {
        "words": words,
        "characters": characters,
        "paragraphs": paragraphs,
        "sentences": sentences,
        "links": links,
        "emails": emails_found,
        "phones": phones_found,
        "currency": ", ".join(currency_symbols) if currency_symbols else "None",
        "capitals": capital_letters,
        "capitalised_words": sum(word[:1].isupper() for word in re.findall(r"[^\W\d_]+", raw_text)),
        "specials": special_characters,
        "avg_word_len": avg_word_len,
        "uppercase_pct": uppercase_pct,
        "reading_time": reading_time,
    }

def compute_email_structure(raw_text):
    lowered = raw_text.lower().strip()
    has_subject = bool(re.search(r'^\s*subject\s*:', raw_text, re.IGNORECASE | re.MULTILINE))
    has_greeting = bool(re.search(GREETING_PATTERN, lowered))
    has_signature = any(phrase_found(w, lowered) for w in SIGNATURE_WORDS)
    has_links = bool(re.search(r'https?://\S+|www\.\S+', raw_text))
    has_attachment_ref = any(phrase_found(w, lowered) for w in ATTACHMENT_WORDS_STRUCT)
    has_button_cta = any(phrase_found(p, lowered) for p in BUTTON_PHRASES)
    return [
        ("Subject", has_subject),
        ("Greeting", has_greeting),
        ("Signature", has_signature),
        ("Hyperlinks", has_links),
        ("Attachment Reference", has_attachment_ref),
        ("Call-to-Action Button", has_button_cta),
    ]

from pathlib import Path
from io import BytesIO
from datetime import datetime
import time, uuid, joblib

def load_model():
    root = Path(__file__).resolve().parent
    folder = root / 'models' if (root / 'models').exists() else root
    if not all((folder / name).is_file() for name in ("spam_model.pkl", "tfidf_vectorizer.pkl")):
        raise FileNotFoundError("Place both trusted fitted files in the models directory.")
    m = joblib.load(folder / 'spam_model.pkl')
    v = joblib.load(folder / 'tfidf_vectorizer.pkl')
    if list(m.classes_) != [0, 1] or m.n_features_in_ != len(v.get_feature_names_out()):
        raise ValueError('Incompatible model or class mapping')
    return m, v

def extract(name, data):
    if not data or len(data) > MAX_FILE:
        raise ValueError('Choose a non-empty file up to 12 MB.')
    text = extract_text(name, data)
    if len(text) > MAX_TEXT:
        raise ValueError('Extracted text exceeds 100,000 characters. Choose a shorter file.')
    return text


def extract_text(name, data):
    ext = Path(name).suffix.lower()
    if ext == '.txt':
        if data.startswith((b'\xff\xfe', b'\xfe\xff')):
            return data.decode('utf-16').strip()
        try:
            return data.decode('utf-8-sig').strip()
        except UnicodeDecodeError:
            return data.decode('cp1252').strip()
    if ext == '.pdf':
        from PyPDF2 import PdfReader
        pdf = PdfReader(BytesIO(data))
        if pdf.is_encrypted:
            raise ValueError('Export an unlocked copy of the PDF before uploading.')
        if len(pdf.pages) > 80:
            raise ValueError('Choose a PDF with up to 80 pages.')
        return '\n'.join(page.extract_text() or '' for page in pdf.pages).strip()
    if ext == '.docx':
        from docx import Document
        document = Document(BytesIO(data))
        lines = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            lines.extend(' '.join(cell.text for cell in row.cells) for row in table.rows)
        return '\n'.join(lines).strip()
    if ext in {'.png','.jpg','.jpeg','.webp'}:
        import pytesseract
        from PIL import Image, ImageOps
        path = _locate_tesseract()
        if not path: raise RuntimeError('Install Tesseract OCR first (see README).')
        pytesseract.pytesseract.tesseract_cmd = path
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > 25_000_000:
                raise ValueError('Choose an image up to 25 megapixels.')
            return pytesseract.image_to_string(ImageOps.exif_transpose(image).convert('RGB'), lang='eng', timeout=30).strip()
    raise ValueError('Unsupported file type')

def assemble_scan_text(subject, body):
    return "\n".join(part for part in (subject, body) if part.strip())


def scan(body, subject, sender, source, model, vectorizer):
    start = time.perf_counter()
    if not body.strip(): raise ValueError('Enter a message or extract a readable attachment.')
    if len(body) > MAX_TEXT:
        raise ValueError('Limit the message body to 100,000 characters.')
    raw = assemble_scan_text(subject, body)
    cleaned = preprocess_text(raw)
    if not cleaned: raise ValueError('No usable words after preprocessing.')
    x = vectorizer.transform([cleaned])
    if not x.nnz: raise ValueError('No known model vocabulary; prediction withheld.')
    p = model.predict_proba(x)[0]
    pred = int(model.predict(x)[0])
    names = vectorizer.get_feature_names_out()
    contributions = sorted([(str(names[i]),float(w*model.coef_[0,i])) for i,w in zip(x.indices,x.data)],key=lambda z:abs(z[1]),reverse=True)
    structure = dict(compute_email_structure(body)); structure['Subject'] = bool(subject.strip()) or structure['Subject']
    return dict(
        id=uuid.uuid4().hex[:8], time=datetime.now().isoformat(timespec="seconds"),
        subject=subject, sender=sender, body=body, source=source,
        scan_text=raw, model_input=cleaned, spam=bool(pred),
        risk=float(p[1] * 100), confidence=float(p[pred] * 100),
        features=contributions, keywords=find_suspicious_phrases(raw),
        signals=compute_reasoning_signals(raw), categories=compute_threat_categories(raw),
        summary=compute_scan_summary(raw), structure=structure,
        intercept=float(model.intercept_[0]), log_odds=float(model.decision_function(x)[0]),
        tokens=len(cleaned.split()), active=int(x.nnz), ms=(time.perf_counter()-start)*1000,
    )

def report_sections(record):
    from desk_features import analyze_links, review_risk
    from presentation import explain_prediction, next_action, review_title, status

    raw = record.get("scan_text") or assemble_scan_text(record["subject"], record["body"])
    links = analyze_links(raw)

    verdict = "Spam" if record["spam"] else "Ham"
    return [
        ("Review details", [
            f'Review ID | {record["id"]}',
            f'Date | {record["time"].replace("T", " ")}',
            f'Subject | {record["subject"].strip() or review_title(record)}',
            f'Sender | {record["sender"] or "Unspecified"}',
            f'Source | {record["source"]}',
        ]),
        ("Model summary", [
            f'Model verdict | {verdict}',
            f'Screening status | {status(record)}',
            f'Spam probability | {record["risk"]:.2f}%',
            f'Confidence in predicted class | {record["confidence"]:.2f}%',
        ]),
        ("Review priority", [review_risk(record, links) + " | Review heuristic"]),
        ("URL structure", [f"{len(links)} detected URL(s). Destinations and reputation were not checked."]),
        ("Model explanation", [explain_prediction(record)]),
        ("Recommended next action", [next_action(record)]),
        ("Wording cues", [
            "Keywords | " + (", ".join(record["keywords"]) or "None"),
            "Context | " + (", ".join(record["signals"]) or "None"),
            *(f'{category["name"]} | {", ".join(category["hits"]) or "No listed matches"}'
              for category in record["categories"]),
            "Matches identify wording patterns for review.",
        ]),
        ("Safety disclaimer", ["Text screening cannot authenticate the sender or establish that a link or attachment is safe."]),
        ("Top fitted contributions (spam log-odds)", [
            f"{word} | {value:+.4f}" for word, value in record["features"][:10]
        ]),
    ]


def report(record):
    blocks = ["LITTLE MAIL DESK | Scan report"]
    blocks.extend("\n".join([title, *lines]) for title, lines in report_sections(record))
    return "\n\n".join(blocks)


def pdf_report(record):
    from fpdf import FPDF

    def printable(text):
        return text.encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=16)
    pdf.set_title("Little Mail Desk | Scan report")
    pdf.add_page()
    pdf.set_fill_color(232, 224, 240)
    pdf.set_text_color(57, 45, 57)
    pdf.set_font("Times", "B", 23)
    pdf.cell(0, 17, "Little Mail Desk", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=11)
    pdf.cell(0, 8, "Email review report", new_x="LMARGIN", new_y="NEXT")
    for title, lines in report_sections(record):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(129, 63, 88)
        pdf.cell(0, 7, printable(title), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(57, 45, 57)
        pdf.set_font("Helvetica", size=10)
        for line in lines:
            pdf.multi_cell(0, 5, printable(line), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
