from collections import Counter
from base64 import b64encode
from datetime import date, datetime
from html import escape
from json import dumps
from pathlib import Path
import re

import streamlit as st

from stationery import heading_stamp, stamp

import engine
import buddy
import desk_features as desk
from presentation import (
    ILLUSTRATION, SAMPLES, CATEGORY_CONTEXT, badge, cue_count, next_action,
    probability, reader, status, styles, distribution, timeline,
    review_title, explain_prediction, wording_cues,
)

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Little Mail Desk", page_icon=str(ROOT / "favicon.png"),
                   layout="wide", initial_sidebar_state="expanded")
logo_data = b64encode((ROOT / "logo.svg").read_bytes()).decode("ascii")
brand_mark = f'<img class="brand-mark" src="data:image/svg+xml;base64,{logo_data}" alt="">' 
s = st.session_state
for key, value in {
    "page": "Home", "dark": False, "history": [], "selected": None,
    "draft": {"sender": "", "subject": "", "body": ""}, "source": "Pasted text",
    "buddy_messages": [], "buddy_context": None, "buddy_previous": "", "buddy_ignored_id": None,
    "buddy_turn": 0, "source_body": None, "upload_generation": 0, "attachment_message": "",
}.items():
    s.setdefault(key, value)

st.html(styles(s.dark, Path(__file__).with_name("theme.css")))


@st.cache_resource
def models():
    return engine.load_model()


try:
    model, vectorizer = models()
    model_error = ""
except Exception as exc:
    model, vectorizer = None, None
    model_error = str(exc)


def navigate(page):
    s.page = page
    s.confirm_clear = False


def nav(label, page, *, primary=False, key=None):
    st.button(label, key=key, width="stretch", on_click=navigate, args=(page,),
              type="primary" if primary else "secondary")


def open_review(record):
    s.selected = record
    navigate("Results")


def heading(section, title, description):
    st.html(f'<header class="page-title letter-head"><div><p class="eyebrow">{escape(section)}</p>'
            f'<h1>{escape(title)}</h1><p>{escape(description)}</p></div>{heading_stamp(section)}</header>')


def empty(title, description, action="Scan an Email", page="Scan Email"):
    with st.container(key="empty_state", border=True):
        st.html(f'<div class="empty-note">{brand_mark}'
                f'<h3>{escape(title)}</h3><p>{escape(description)}</p></div>')
        nav(action, page, primary=True, key="empty_action")


PAGES = ("Home", "Scan Email", "Results", "AI Insights", "Scan History", "Compare", "Mail Buddy", "About", "Playground", "Analytics", "Quiz", "Safety Centre", "Learning Centre")
if s.page not in PAGES:
    s.page = "Home"
with st.sidebar:
    st.html('<div class="identity">' + brand_mark +
            '<div>Little Mail Desk<small>Your mail, mindfully.</small></div></div>')
    groups = (
        ("Your desk", (("Home", "home"), ("Scan Email", "mail"), ("Results", "fact_check"),
                       ("AI Insights", "insights"), ("Scan History", "history"), ("Compare", "compare"),
                       ("Analytics", "monitoring"), ("Mail Buddy", "forum"))),
        ("Practise & learn", (("Playground", "science"), ("Quiz", "quiz"),
                              ("Safety Centre", "verified_user"), ("Learning Centre", "school"))),
        ("Little Mail Desk", (("About", "info"),)),
    )
    for group, items in groups:
        st.html(f'<div class="nav-group">{group}</div>')
        for page, icon in items:
            st.button(page, key=f"nav_{page}", icon=f":material/{icon}:", width="stretch",
                      type="primary" if page == s.page else "secondary", on_click=navigate, args=(page,))
    st.divider()
    st.toggle("Dark mode", key="dark")
    model_label = "Fitted model ready" if model is not None else "Model setup required"
    model_status = "safe" if model is not None else "suspicious"
    st.html(f'<span class="status {model_status}">{model_label}</span>')
    st.caption("Image OCR ready" if engine._locate_tesseract() else "Image OCR setup required")
    st.html('<div class="sidebar-postmark" aria-hidden="true">' + stamp("plane", "blush") + '</div>')

if model_error:
    st.error(f"Model unavailable. {model_error}")


def history_rows(records):
    for item in records:
        with st.container(border=True, key=f'row_{item["id"]}'):
            info, verdict, action = st.columns([3.8, 1.8, 1.15], vertical_alignment="center")
            with info:
                st.html(f'<div class="row-heading">{escape(review_title(item))}</div>'
                        f'<div class="meta">{escape(item["time"].replace("T", " "))} '
                        f'&middot; {escape(item["sender"] or item["source"])}</div>')
            with verdict:
                st.html(badge(item) + f'<div class="meta">{item["risk"]:.1f}% spam probability</div>')
            action.button("Open", key=f'open_{item["id"]}', width="stretch", on_click=open_review, args=(item,))


def home():
    with st.container(key="hero"):
        letter, collage = st.columns([1, 1.14], vertical_alignment="center", gap="large")
        with letter, st.container(key="hero_letter"):
            st.html('<div class="hero-brand">' + brand_mark +
                    '<span>Welcome to Little Mail Desk</span></div>'
                    '<h1 class="letterpress-title">Your mail,<br><em>mindfully.</em></h1>'
                    '<p class="letterpress-intro">Give a message a second look before you click, reply, or share.</p>')
            scan_link, sample_link = st.columns(2)
            with scan_link:
                nav("Scan an Email", "Scan Email", primary=True)
            with sample_link:
                nav("Try Sample Email", "Playground")
        with collage:
            artwork = ROOT / "stationery-collage.jpg"
            if artwork.is_file():
                st.image(str(artwork), width="stretch")
            else:
                st.html(ILLUSTRATION)
    features = (
        ("Spam detection", "Review pasted text, documents and screenshots.", "Scan Email", "scan", "blush"),
        ("Phishing awareness", "Practise spotting suspicious requests.", "Safety Centre", "shield", "sage"),
        ("Model insights", "See which terms influenced a fitted prediction.", "AI Insights", "insights", "lavender"),
        ("Mail Buddy", "Get local guidance or draft an editable reply.", "Mail Buddy", "buddy", "gold"),
    )
    with st.container(key="home_features"):
        st.subheader("Things you can do")
        for pair in (features[:2], features[2:]):
            for column, (title, detail, page, motif, tone) in zip(st.columns(2), pair):
                with column, st.container(key=f"postcard_{motif}", border=True):
                    st.html(f'<div class="postcard-heading">{stamp(motif, tone)}'
                            f'<div><h3>{escape(title)}</h3><p>{escape(detail)}</p></div></div>')
                    nav("Open " + title, page)
    with st.container(key="desk_brief"):
        note, quick = st.columns([1.5, 1], gap="large")
        with note:
            tip = buddy.CHECKLIST[date.today().toordinal() % len(buddy.CHECKLIST)]
            st.html(f'<aside class="desk-note">{stamp("seal", "gold")}'
                    f'<div><strong>Daily safety tip</strong><p>{escape(tip)}</p></div></aside>')
        with quick, st.container(key="quick_actions", border=True):
            st.subheader("Quick actions")
            nav("Try sample emails", "Playground")
            nav("View security analytics", "Analytics")
            nav("Take the phishing quiz", "Quiz")
    counts = Counter(status(record) for record in s.history)
    metrics = (
        ("Total scans", len(s.history), "total"),
        ("Spam", counts["Spam"], "spam"),
        ("Safe (Ham)", counts["Safe"], "safe"),
        ("Suspicious", counts["Suspicious"], "suspicious"),
    )
    st.html('<section class="metrics" aria-label="Session scan counts">' + "".join(
        f'<div class="metric-tile {tone}"><span>{label}</span><strong>{number}</strong></div>'
        for label, number, tone in metrics
    ) + "</section>")
    st.caption("Suspicious means the model predicted Ham and wording cues were found. Safe is a screening label.")
    activity, analytics = st.columns([1.35, 1], gap="large")
    with activity:
        st.subheader("Recent activity")
        if s.history:
            history_rows(s.history[:3])
            nav("View scan history", "Scan History")
        else:
            empty("Your desk is clear", "Completed scans will appear here.")
    with analytics:
        with st.container(border=True, key="analytics"):
            st.subheader("Session distribution")
            st.html(distribution(counts))
            if s.history:
                st.html(timeline(s.history))
    composer(embedded=True)
    with st.container(border=True, key="editorial"):
        st.html('<h3>Your inbox deserves a second look.</h3><p>Practise with sample messages, '
                'or compare two completed reviews side by side.</p>')
        left, right = st.columns(2)
        with left:
            st.button("Open sample library", width="stretch", on_click=show_samples)
        with right:
            nav("Compare reviews", "Compare")
    st.html('<section class="workflow"><article><strong>Read the message</strong><p>Paste text or extract a document or screenshot.</p></article><article><strong>See the fitted verdict</strong><p>Review the spam probability and learned features.</p></article><article><strong>Decide what to do</strong><p>Check wording cues and ask Mail Buddy for guidance.</p></article></section>')


def show_samples():
    navigate("Scan Email")
    s.show_samples = True


def sync_draft(field):
    s.draft[field] = s[f"compose_{field}"]


def replace_draft(sender="", subject="", body="", *, source="Pasted text", reset_upload=True):
    for field, value in {"sender": sender, "subject": subject, "body": body}.items():
        s.draft[field] = value
        s[f"compose_{field}"] = value
    s.source = source
    s.source_body = body if source != "Pasted text" else None
    s.has_extracted_text = False
    s.attachment_message = ""
    s.scan_error = ""
    if reset_upload:
        s.upload_generation += 1


def scenario_library():
    return {f"{sample.category} | {sample.subject}": sample for sample in desk.SAMPLES}


def load_sample(label):
    sample = scenario_library().get(label)
    sender, subject, body = (sample.sender, sample.subject, sample.body) if sample else SAMPLES[label]
    replace_draft(sender, subject, body, source=f"Sample | {label}")


def extract_upload(upload):
    try:
        text = engine.extract(upload.name, upload.getvalue())
        if not text:
            raise ValueError("No readable text found. For an image-only PDF, upload screenshots of its pages.")
    except Exception as exc:
        s.attachment_message = str(exc)
        s.attachment_ok = False
    else:
        replace_draft(s.compose_sender, s.compose_subject, text, source=upload.name, reset_upload=False)
        s.has_extracted_text = True
        s.attachment_ok = True
        s.attachment_message = f"Extracted into the composer from {upload.name}."


def new_review():
    replace_draft()
    navigate("Scan Email")


def edit_review(record):
    replace_draft(record["sender"], record["subject"], record["body"], source=f'Rescan | {record["id"]}')
    navigate("Scan Email")


def run_scan(sample=None):
    draft = {field: s[f"compose_{field}"] for field in s.draft}
    source = s.source
    if s.source_body is not None and draft["body"] != s.source_body:
        source = f"Edited | {source}"
    s.scan_error = ""
    try:
        with st.spinner("Reviewing the message..."):
            record = engine.scan(draft["body"], draft["subject"], draft["sender"], source, model, vectorizer)
    except LookupError:
        s.scan_error = "Run python -m nltk.downloader punkt punkt_tab stopwords to set up language resources."
    except Exception as exc:
        s.scan_error = str(exc)
    else:
        if sample is not None:
            record["sample_category"] = sample.category
        s.history.insert(0, record)
        s.buddy_context = None
        s.buddy_previous = ""
        open_review(record)


def composer(embedded=False):
    if embedded:
        st.subheader("Scan at your desk")
    else:
        heading("Email scanner", "Compose a review", "Paste a message or bring in text from a file. Review the preview before scanning.")
    for field, value in s.draft.items():
        s.setdefault(f"compose_{field}", value)
    editor, tools = st.columns([1.65, 1], gap="large")
    with editor, st.container(border=True, key="composer"):
        st.subheader("Message draft", divider="gray")
        sender = st.text_input("Sender email (optional)", key="compose_sender", max_chars=320,
                               placeholder="name@example.com", on_change=sync_draft, args=("sender",))
        if sender.strip() and not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", sender.strip()):
            st.warning("Check the sender format. You can still scan the message.")
        st.text_input("Subject (optional)", key="compose_subject", max_chars=500,
                      on_change=sync_draft, args=("subject",))
        if s.get("has_extracted_text"):
            st.info("Review the extracted text below against the screenshot. You can correct any OCR errors before scanning.")
        st.text_area("Message body", key="compose_body", height=240, max_chars=engine.MAX_TEXT,
                     placeholder="Paste the email or message here...", on_change=sync_draft, args=("body",))
        st.caption("The model reads the subject and body. The sender is shown for reference.")
        scan, reset = st.columns([2, 1])
        scan.button("Scan Email", key="scan_submit", type="primary", width="stretch", disabled=model is None, on_click=run_scan)
        if s.get("scan_error"):
            st.error(s.scan_error)
        reset.button("Clear draft", width="stretch", on_click=replace_draft)
    with tools:
        with st.container(border=True, key="attachment_tray"):
            st.subheader("Attachment tray")
            upload = st.file_uploader("Drop or browse for a message file", type=["png", "jpg", "jpeg", "webp", "pdf", "docx", "txt"],
                                      key=f"attachment_{s.upload_generation}")
            st.caption("PNG, JPEG, WEBP, PDF, DOCX or TXT. Up to 12 MB. Extraction replaces the message body.")
            st.button("Extract into composer", width="stretch", disabled=upload is None,
                      on_click=extract_upload, args=(upload,))
            if s.attachment_message:
                (st.success if s.attachment_ok else st.error)(s.attachment_message)
        with st.expander("Sample email library", expanded=s.get("show_samples", False)):
            label = st.selectbox("Choose a sample", [*SAMPLES, *scenario_library()], key="composer_sample")
            case = scenario_library().get(label)
            if case:
                st.caption(case.lesson)
            st.button("Load sample", width="stretch", on_click=load_sample, args=(label,))
    with st.expander("Email preview", expanded=not embedded):
        st.html(reader(s.compose_sender, s.compose_subject, s.compose_body))
        if s.get("has_extracted_text"):
            st.caption("The preview reflects your edits. If the screenshot already contains the subject, leave the separate Subject field blank to avoid including it twice.")


def active_buddy_context():
    if s.buddy_context:
        return s.buddy_context
    if s.history and s.history[0]["id"] != s.buddy_ignored_id:
        return buddy.scan_context(s.history[0])
    return None


def open_buddy(record, question=None):
    s.buddy_context = buddy.scan_context(record)
    s.buddy_previous = ""
    navigate("Mail Buddy")
    if question:
        buddy_message(question)


def buddy_message(question):
    question = question.strip()
    if not question:
        return
    with st.spinner("Mail Buddy is checking the context..."):
        response = buddy.respond(question, active_buddy_context(), s.buddy_previous)
    stamp = datetime.now().strftime("%H:%M")
    s.buddy_turn += 1
    s.buddy_previous = response.intent
    s.buddy_messages = [*s.buddy_messages[-18:], (question, response.text, stamp, response.draft)]


def clear_buddy():
    s.buddy_messages = []
    s.buddy_context = None
    s.buddy_previous = ""
    s.buddy_ignored_id = s.history[0]["id"] if s.history else None


def copy_buddy_text(text, label):
    # Only static script is executable. Message content is escaped into a textarea.
    clipboard = """
    <script>
    (() => {
        const button = document.getElementById("buddy-copy-button");
        const text = document.getElementById("buddy-copy-value");
        const status = document.getElementById("buddy-copy-status");
        button.onclick = async () => {
            try {
                await navigator.clipboard.writeText(text.value);
                status.textContent = "Copied";
            } catch {
                text.focus();
                text.select();
                status.textContent = "Text selected. Press Ctrl+C or Command+C.";
            }
        };
    })();
    </script>
    """
    st.html(f'<div class="buddy-copy"><textarea id="buddy-copy-value" aria-label="Text to copy" readonly>{escape(text)}</textarea>'
            f'<button type="button" id="buddy-copy-button">{escape(label)}</button>'
            '<span id="buddy-copy-status" role="status"></span></div>' + clipboard, unsafe_allow_javascript=True)


def safety_checklist(prefix):
    with st.expander("Email safety checklist"):
        for i, item in enumerate(buddy.CHECKLIST):
            st.checkbox(item, key=f"{prefix}_check_{i}")
        st.html(f'<a class="guidance-link" href="{escape(buddy.SOURCE, quote=True)}" target="_blank" '
                'rel="noopener noreferrer">Read CISA phishing guidance</a>')


def email_preview(text, identifier, label):
    # IDs are assigned by the caller. Email content is escaped into a text node.
    panel_id = f"email-preview-{identifier}"
    script = """
    <script>
    (() => {
        const panel = document.getElementById(PANEL_ID);
        if (!panel) return;
        const code = panel.querySelector("code");
        const message = panel.querySelector("[role=status]");
        panel.querySelector("button").onclick = async () => {
            try {
                await navigator.clipboard.writeText(code.textContent);
                message.textContent = "Copied";
            } catch {
                const range = document.createRange();
                range.selectNodeContents(code);
                const selection = window.getSelection();
                selection.removeAllRanges();
                selection.addRange(range);
                message.textContent = "Text selected. Press Ctrl+C or Command+C.";
            }
        };
    })();
    </script>
    """.replace("PANEL_ID", dumps(panel_id))
    st.html(f'<section class="email-preview" id="{panel_id}" aria-label="{escape(label)}">'
            f'<pre tabindex="0"><code>{escape(text)}</code></pre><div class="preview-actions">'
            f'<button type="button">Copy {escape(label)}</button><span role="status"></span>'
            '</div></section>' + script, unsafe_allow_javascript=True)


def mail_buddy():
    heading("Mail Buddy", "A second opinion for your inbox",
            "Get scan explanations, reply advice and editable reply drafts with local rules.")
    context = active_buddy_context()
    mode = st.radio("Assistant mode", ("Explain", "Protect", "Assist"), horizontal=True, key="buddy_mode")
    conversation, guide = st.columns([1.8, 1], gap="large")
    with conversation, st.container(border=True, key="buddy_conversation"):
        st.html('<div class="buddy-greeting">' + brand_mark + '<div><strong>Mail Buddy</strong>'
                '<p>Ask what a scan found or get help deciding how to respond.</p></div></div>')
        if context:
            st.caption("Using the review opened from Results." if s.buddy_context else "Using the latest session scan.")
        else:
            st.caption("No scan attached. General email help is available.")
        with st.container(height=350, autoscroll=True, key="buddy_thread"):
            if not s.buddy_messages:
                st.caption("Choose a suggested question or ask your own.")
            for question, response, stamp, draft in s.buddy_messages:
                for role, text, tone in (("You", question, "user"), ("Mail Buddy", response, "assistant")):
                    st.html(f'<div class="chat-bubble {tone}"><strong>{role}</strong>'
                            f'<time>{stamp}</time><p>{escape(text)}</p></div>')
                if draft:
                    st.html(f'<div class="chat-bubble assistant buddy-draft"><p>{escape(draft)}</p></div>')
        with st.form("buddy_send", clear_on_submit=True):
            entry, send = st.columns([4, 1.25], vertical_alignment="bottom")
            entry.text_input("Ask Mail Buddy", key="buddy_question", max_chars=400, placeholder="Should I reply to this email?")
            send.form_submit_button("Send", icon=":material/send:", type="primary", width="stretch",
                                    on_click=lambda: buddy_message(s.buddy_question))
        if s.buddy_messages:
            _, response, _, draft = s.buddy_messages[-1]
            if draft:
                edited = st.text_area("Edit reply before copying", value=draft, key=f"buddy_draft_{s.buddy_turn}",
                                      height=120, max_chars=4000)
                copy_buddy_text(edited, "Copy Reply")
            else:
                with st.expander("Copy latest answer"):
                    copy_buddy_text(response, "Copy Answer")
    with guide, st.container(border=True):
        st.subheader("Suggested questions")
        for i, question in enumerate(mode_questions(mode, context)):
            st.button(question, key=f"buddy_prompt_{i}", width="stretch", on_click=buddy_message, args=(question,))
        safety_checklist("buddy")
        if s.buddy_messages or context:
            st.button("Clear chat and scan context", on_click=clear_buddy)
        st.caption("Mail Buddy works locally. It cannot verify sender identity, links or attachments.")


def structure(record):
    a, b = st.columns(2)
    with a:
        st.markdown("**Message structure**")
        for label, present in record["structure"].items():
            st.text(f'{label} | {"Present" if present else "Undetected"}')
    with b:
        st.markdown("**Message statistics**")
        for label, value in record["summary"].items():
            display = f"{value:.2f}" if isinstance(value, float) else value
            st.text(f'{label.replace("_", " ").capitalize()} | {display}')


def exports(record):
    with st.container(border=True, key="export_centre"):
        st.subheader("Export centre")
        st.caption("Save this review, including the model verdict and wording cues.")
        filename = f'little-mail-desk-{record["id"]}'
        text, pdf = st.columns(2)
        text.download_button("Download TXT", engine.report(record), filename + ".txt", "text/plain", width="stretch", on_click="ignore")
        try:
            data = engine.pdf_report(record)
        except Exception as exc:
            pdf.caption(f"PDF export unavailable. {exc}")
        else:
            pdf.download_button("Download PDF", data, filename + ".pdf", "application/pdf", width="stretch", on_click="ignore")


def results(record):
    heading("Smart email risk report", review_title(record), f'Review {record["id"]} | {record["time"].replace("T", " ")}')
    links = desk.analyze_links(record.get("scan_text") or engine.assemble_scan_text(record["subject"], record["body"]))
    risk = desk.review_risk(record, links)
    if record.get("sample_category"):
        st.info("Educational sample category | " + record["sample_category"] + ". The fitted model prediction is shown separately.")
    main, details = st.columns([1.4, 1], gap="large")
    with main:
        st.html(f'<section class="verdict {status(record).lower()}">{badge(record)}'
                f'<h2>{"Spam prediction" if record["spam"] else "Ham prediction"}</h2>'
                '<p>Review the message context and cues before deciding what to do.</p></section>')
        with st.container(border=True, key="next_action"):
            st.subheader("Recommended next action")
            st.write(next_action(record))
            st.subheader("Why did we flag this email?")
            st.write(explain_prediction(record))
            st.caption("These are fitted TF-IDF × Logistic Regression contributions, expressed in spam log-odds.")
            for term, value in record["features"][:4]:
                st.text(f"{term} | {value:+.4f} spam log-odds")
            matching = [term for term, value in record["features"] if (value > 0 if record["spam"] else value < 0)]
            st.text(", ".join(matching[:5]) if matching else "The model baseline contributed to this verdict.")
            st.caption("The fitted model uses stemmed terms. For example, schedule may appear as schedul.")
            nav("Explore model contributions", "AI Insights")
            st.button("Ask Mail Buddy about this scan", icon=":material/forum:", width="stretch", on_click=open_buddy, args=(record,))
    with details, st.container(border=True, key="probabilities"):
        st.subheader("Model summary")
        st.write("Prediction | " + ("Spam" if record["spam"] else "Safe (Ham model class)"))
        st.write("Review priority | " + risk)
        st.caption("High starts at 75% model spam probability. Medium means a spam verdict, wording cues, or flagged URL structure. Low means none of those signals were present.")
        st.html(probability("Spam probability", record["risk"], "spam"))
        st.html(probability("Confidence in predicted class", record["confidence"], "safe"))
        st.caption("These are model outputs. Evaluate the message and sender before acting.")
        st.button("Edit and rescan", width="stretch", on_click=edit_review, args=(record,))
        st.button("Scan another email", key="another", width="stretch", on_click=new_review)
    with st.expander("Ask Mail Buddy about this result", expanded=True):
        questions = buddy.suggestions(buddy.scan_context(record))
        columns = st.columns(2)
        for i, question in enumerate(questions):
            columns[i % 2].button(question, key=f"result_buddy_{i}", width="stretch",
                                    on_click=open_buddy, args=(record, question))
    link_report(links)
    reply_panel(record)
    st.subheader("Detection breakdown")
    st.caption("Rule-based indicators use the scanned subject and body. A zero means no listed phrase matched. The ML model can still assign weight to ordinary words.")
    if not any(item["count"] for item in record["categories"]):
        st.info("No listed phrases matched in any of the five threat categories.")
    st.caption("Keyword matches are review cues. They cannot establish phishing or malware.")
    categories = "".join(
        f'<article><div><strong>{escape(item["name"])}</strong><span>{item["count"]}</span></div>'
        f'<p>{escape(CATEGORY_CONTEXT[item["name"]])}</p><small>{escape(", ".join(item["hits"]) or "No listed matches")}</small></article>'
        for item in record["categories"]
    )
    st.html(f'<section class="category-grid">{categories}</section>')
    with st.expander("Suspicious keywords and contextual cues"):
        st.text(", ".join(record["keywords"]) or "No listed keywords")
        st.text(", ".join(record["signals"]) or "No listed contextual cues")
    with st.expander("Message structure and statistics"):
        structure(record)
    with st.expander("Original message"):
        st.caption(f'Source | {record["source"]}')
        st.html(reader(record["sender"], record["subject"], record["body"]))
    with st.expander("Scanned email"):
        scan_text = record["scan_text"] if "scan_text" in record else engine.assemble_scan_text(record["subject"], record["body"])
        st.caption("The complete subject and body used for this scan. The sender field is excluded.")
        email_preview(scan_text, "scanned", "scanned email")
        if "model_input" in record:
            st.caption("Exact preprocessed text sent to the fitted TF-IDF vectoriser.")
            email_preview(record["model_input"], "preprocessed", "preprocessed text")
    safety_checklist("result")
    exports(record)


def insights(record):
    heading("Decision explorer", "What shaped the verdict?", "The charts show how vocabulary in this message changed the fitted model score.")
    with st.container(border=True, key="insight_summary"):
        st.subheader("Why this verdict?")
        st.write(explain_prediction(record))
        st.caption("A learned term can influence the model even when no fixed security rule matches.")
    scale = max((abs(value) for _, value in record["features"]), default=1) or 1
    left, right = st.columns(2, gap="large")
    for column, positive, label in ((left, True, "Toward spam"), (right, False, "Toward ham")):
        with column, st.container(border=True):
            st.subheader(label)
            rows = [(term, value) for term, value in record["features"] if (value > 0 if positive else value < 0)]
            for term, value in rows[:8]:
                st.html(probability(term, abs(value) / scale * 100, "spam" if positive else "safe", f"{value:+.4f} log-odds"))
            if not rows:
                st.caption("No active features contributed in this direction.")
    with st.expander("Message structure and statistics"):
        structure(record)
    with st.expander("Technical details"):
        st.write("A contribution equals the fitted TF-IDF weight multiplied by the corresponding Logistic Regression coefficient. Both lists share the same bar scale.")
        metrics = (
            ("Intercept", f'{record["intercept"]:+.4f}', "Baseline spam log-odds before any words contribute."),
            ("Decision score", f'{record["log_odds"]:+.4f}', "Baseline plus all active feature contributions, in log-odds."),
            ("Processed tokens", record["tokens"], "Number of tokens remaining after preprocessing."),
            ("Active features", record["active"], "Number of fitted vocabulary entries with nonzero TF-IDF values."),
        )
        columns = st.columns(2)
        for i, (label, value, help_text) in enumerate(metrics):
            columns[i % 2].metric(label, value, help=help_text, border=True)
        st.caption(f'Processing time: {record["ms"]:.1f} ms')
    nav("Open full report", "Results")


def clear_history():
    s.history.clear()
    s.pop("report_reply", None)
    clear_buddy()
    s.selected = None
    s.confirm_clear = False
    for key in ("compare_left", "compare_right", "history_day", "history_search", "history_status", "history_sort"):
        s.pop(key, None)


def history():
    heading("Activity", "Scan history", "Browse and reopen reviews from this session.")
    if not s.history:
        empty("No reviews yet", "Scan an email to start your history.")
        return
    q, verdict, day, order = st.columns([2, 1, 1.3, 1.1])
    query = q.text_input("Search reviews", placeholder="Subject, sender or message", key="history_search").strip().casefold()
    selected_status = verdict.selectbox("Status", ["All", "Safe", "Suspicious", "Spam"], key="history_status")
    dates = sorted({date.fromisoformat(item["time"][:10]) for item in s.history}, reverse=True)
    selected_day = day.selectbox("Date", [None, *dates], format_func=lambda value: value.isoformat() if value else "All dates",
                                 key="history_day")
    sort_order = order.selectbox("Sort", ["Newest first", "Oldest first"], key="history_sort")
    records = [
        item for item in s.history
        if (not query or any(query in item[field].casefold() for field in ("subject", "sender", "body", "source")))
        and (selected_status == "All" or status(item) == selected_status)
        and (not selected_day or item["time"].startswith(selected_day.isoformat()))
    ]
    if sort_order == "Oldest first":
        records.reverse()
    st.caption(f"{len(records)} of {len(s.history)} reviews")
    if records:
        history_rows(records)
    else:
        st.info("No reviews match these filters.")
    st.button("Clear history", on_click=lambda: s.update(confirm_clear=True))
    if s.get("confirm_clear"):
        st.warning("Remove all completed reviews from this session?")
        yes, no = st.columns(2)
        yes.button("Confirm clear", on_click=clear_history)
        no.button("Cancel", on_click=lambda: s.update(confirm_clear=False))


def compare():
    heading("Compare", "Review messages side by side", "Compare fitted-model results and the wording cues from two reviews.")
    if len(s.history) < 2:
        empty("Two reviews are needed", "Complete two scans to compare their model scores and wording cues.")
        return
    records = {record["id"]: record for record in s.history}

    def label(identifier):
        record = records[identifier]
        return f'{review_title(record)} | {record["time"].replace("T", " ")} | {identifier}'

    left, right = st.columns(2, gap="large")
    with left:
        first = st.selectbox("First review", list(records), format_func=label, key="compare_left")
    with right:
        second = st.selectbox("Second review", list(records), index=1, format_func=label, key="compare_right")
    if first == second:
        st.info("Choose a different review in the second menu.")
        return
    first_record, second_record = records[first], records[second]
    difference = abs(first_record["risk"] - second_record["risk"])
    st.info(f"Spam probability differs by {difference:.1f} percentage points.")
    shared = wording_cues(first_record) & wording_cues(second_record)
    st.caption("Shared wording cues: " + (", ".join(sorted(shared)) or "None detected"))
    for column, identifier in ((left, first), (right, second)):
        record = records[identifier]
        with column, st.container(border=True):
            st.html(badge(record))
            st.text(review_title(record))
            st.html(probability("Spam probability", record["risk"], "spam"))
            st.write(explain_prediction(record))
            other = second_record if identifier == first else first_record
            unique = wording_cues(record) - wording_cues(other)
            st.text("Unique wording cues: " + (", ".join(sorted(unique)) or "None detected"))
            st.write(next_action(record))
            for category in record["categories"]:
                if category["hits"]:
                    st.text(f'{category["name"]} | {", ".join(category["hits"])}')
            st.button("Open full report", key=f"compare_open_{identifier}", on_click=open_review, args=(record,))


def about():
    st.html('<div class="about-brand">' + brand_mark + '<span>Your mail, mindfully.</span></div>')
    heading("About the project", "A desk for thoughtful email review", "Little Mail Desk | GNDEC TRCS102 educational prototype")
    st.write("Little Mail Desk screens submitted text for spam and helps you understand which words moved the model's score.")
    stages = (
        ("Extract text", "Paste a message, read a document or extract screenshot text using Tesseract."),
        ("Prepare text", "NLTK tokenises and stems the text before vectorisation."),
        ("Represent the message", "Fitted TF-IDF turns recognised terms into weighted features."),
        ("Predict and explain", "Logistic Regression estimates spam probability. Feature contributions explain its score."),
    )
    st.html('<section class="workflow" aria-label="Model workflow">' + "".join(
        f'<article><strong>{escape(title)}</strong><p>{escape(description)}</p></article>'
        for title, description in stages
    ) + "</section>")
    with st.container(border=True):
        st.subheader("What the application can establish")
        st.write("The classifier estimates how closely the text resembles spam. Verify sender identity and unexpected requests separately. File extraction reads content for review. It provides no binary malware evidence.")
        if vectorizer is not None:
            st.text(f'Fitted vocabulary | {len(vectorizer.get_feature_names_out()):,} terms')
        st.caption("Independent model performance metrics are unavailable.")
    with st.container(border=True, key="awareness"):
        st.subheader("Phishing awareness")
        st.write("Be cautious with urgent demands, unfamiliar links and unexpected requests for credentials or payments.")
        safety_checklist("about")
        nav("Ask Mail Buddy", "Mail Buddy")
    with st.container(border=True):
        st.subheader("Supported inputs")
        st.write("Paste a message or upload TXT, PDF, DOCX, PNG, JPEG or WEBP files. Tesseract reads screenshots when installed.")
        nav("Explore the model glossary", "Learning Centre")
    with st.expander("Windows and OCR setup"):
        st.write("Follow README.md to install Python dependencies and NLTK resources. For image OCR, install Tesseract with English language data and set TESSERACT_CMD if needed.")
        st.code("python -m streamlit run app.py", language="powershell")


def mode_questions(mode, context):
    if not context:
        return buddy.suggestions(None)
    if mode == "Protect":
        return ("What are the warning signs?", "Is this email asking for personal information?", "Should I click the link?")
    if mode == "Assist":
        return ("Draft a professional reply", "Should I reply?", "What should I do next?")
    return buddy.suggestions(context)


def scan_sample(sample):
    replace_draft(sample.sender, sample.subject, sample.body, source="Educational playground")
    navigate("Playground")
    run_scan(sample)


def playground():
    heading("Sample Email Playground", "Try a realistic email", "Educational categories describe each scenario. The fitted model makes its own prediction.")
    sample = st.selectbox("Sample email", desk.SAMPLES, format_func=lambda item: item.subject, key="playground_sample")
    with st.container(border=True):
        st.write("Educational category | " + sample.category)
        st.html(reader(sample.sender, sample.subject, sample.body))
        st.button("Load Sample & Scan", type="primary", disabled=model is None, on_click=scan_sample, args=(sample,))
    if s.get("scan_error"):
        st.error(s.scan_error)


def link_report(links):
    with st.expander("Email Link Analyzer", expanded=bool(links)):
        st.caption("Structural checks only. No website reputation, redirects or destination contents were checked.")
        if not links:
            st.text("No URL detected in the supplied text.")
        for address, flags in links:
            st.text(address)
            st.text("; ".join(flags) if flags else "No listed structural flags.")
        st.caption("A visible-text mismatch can be checked only when both addresses appear explicitly in the scanned text.")


REPLY_PROMPTS = {
    "Professional response": "Draft a professional reply",
    "Polite and brief": "Draft a polite and brief reply",
    "Polite refusal": "Draft a polite refusal reply",
    "Verification request": "Draft a request for clarification reply",
    "Neutral acknowledgement": "Draft a general acknowledgement reply",
}


def generate_reply(record, style):
    response = buddy.compose_reply(REPLY_PROMPTS[style], buddy.scan_context(record))
    if style == "Verification request":
        content = ("Hello [Name],\n\nI received a request that appears to be from your organisation. "
                   "Could you confirm through this official channel whether you sent it and what action, if any, is required?"
                   "\n\nThank you,\n[Your name]")
    else:
        content = response.draft
    turn = s.get("report_reply_turn", 0) + 1
    if turn % 2 == 0:
        content = content.replace("Hello [Name],", "Dear [Name],", 1)
        content = content.replace("Best regards,\n", "Kind regards,\n").replace("Thank you,\n", "Sincerely,\n")
    s.report_reply_turn = turn
    s.report_reply = (record["id"], style, response.text, content)


def reply_panel(record):
    with st.expander("AI Reply Assistant"):
        st.caption("Local, editable templates. Nothing is sent automatically.")
        style = st.selectbox("Reply style", (*REPLY_PROMPTS, "Suspicious email reporting guidance"), key="report_reply_style")
        if style == "Suspicious email reporting guidance":
            st.write("Use your provider's Report phishing control or notify IT through its official channel. Avoid forwarding credentials or verification codes.")
            st.text("Suggested report: I received a message that may be suspicious. Please review it and advise whether further action is needed.")
            return
        if buddy.needs_verification(buddy.scan_context(record)):
            st.warning("Verify the request independently before replying. Use an official channel for any verification draft.")
        st.button("Generate / regenerate reply", on_click=generate_reply, args=(record, style), key="report_generate")
        saved = s.get("report_reply")
        if saved and saved[:2] == (record["id"], style):
            st.caption(saved[2])
            draft = st.text_area("Edit generated reply", value=saved[3], key=f'report_reply_{s.report_reply_turn}', height=135)
            copy_buddy_text(draft, "Copy Reply")


def analytics_page():
    heading("Security Analytics", "Review this session", "Counts and trends are calculated from your scan history.")
    counts, average, ranked = desk.analytics(s.history)
    a, b, c, d = st.columns(4)
    a.metric("Total scanned", len(s.history))
    b.metric("Spam", counts["Spam"])
    c.metric("Safe (Ham without cues)", counts["Safe"])
    d.metric("Average spam probability", f"{average:.1f}%" if average is not None else "No scans")
    st.caption(f'{counts["Suspicious"]} additional Ham scans had review cues.')
    st.html(distribution(counts))
    if s.history:
        st.html(timeline(s.history))
        st.subheader("Recent scan activity")
        history_rows(s.history[:4])
        st.subheader("Most frequent wording cues")
        for cue, count in ranked[:8]:
            st.text(f"{cue} | {count} scans")
        if not ranked:
            st.caption("No wording cues recorded.")
    else:
        nav("Scan a sample", "Playground")


def quiz_submit():
    index = len(s.quiz_answers)
    if index < len(desk.SAMPLES):
        s.quiz_answers.append(s.quiz_choice)
        s.quiz_show = True


def quiz_page():
    heading("Phishing Awareness Quiz", "Practise reviewing emails", "Choose the educational category for each fictional email.")
    s.setdefault("quiz_answers", [])
    s.setdefault("quiz_show", False)
    answered = len(s.quiz_answers)
    score = sum(choice == sample.category for choice, sample in zip(s.quiz_answers, desk.SAMPLES))
    st.metric("Correct answers", f"{score} / {answered}")
    st.progress(answered / len(desk.SAMPLES), text=f"{answered} of {len(desk.SAMPLES)} answered")
    if s.quiz_show:
        sample = desk.SAMPLES[answered - 1]
        st.html(reader(sample.sender, sample.subject, sample.body))
        feedback = st.success if s.quiz_answers[-1] == sample.category else st.info
        feedback(f"Your answer: {s.quiz_answers[-1]}. Expected: {sample.category}.")
        st.write(sample.lesson)
        st.write(sample.action)
        st.button("Show summary" if answered == len(desk.SAMPLES) else "Next email",
                  on_click=lambda: s.update(quiz_show=False))
    elif answered == len(desk.SAMPLES):
        st.subheader(f"Quiz complete: {score} of {answered} correct")
        for sample, answer in zip(desk.SAMPLES, s.quiz_answers):
            st.text(f"{sample.subject} | Your answer: {answer} | Expected: {sample.category}")
        st.button("Restart quiz", on_click=lambda: s.update(quiz_answers=[], quiz_show=False))
    else:
        sample = desk.SAMPLES[answered]
        st.caption(f"Email {answered + 1} of {len(desk.SAMPLES)}")
        st.html(reader(sample.sender, sample.subject, sample.body))
        st.radio("Classify this email", desk.CATEGORIES, index=None, key="quiz_choice")
        st.button("Check answer", disabled=s.quiz_choice is None, on_click=quiz_submit)


def safety_centre():
    heading("Email Safety Centre", "Check before you act", "Practical checks for links, files, unusual requests and sender identity.")
    checks = (
        ("Phishing cues", "Look for an unexpected deadline, an unfamiliar sender address, a credential request or a link that differs from the address it displays."),
        ("Common scams", "Treat unexpected prizes, fees for a job offer, delivery charges and changed payment instructions as reasons to verify the request."),
        ("Attachments", "Confirm unexpected attachments with the sender through a channel you already trust before opening them."),
        ("Passwords and OTPs", "Keep passwords and verification codes private. Use multifactor authentication and open account settings directly."),
        ("Sender verification", "Check the full sender address and confirm sensitive requests using contact information obtained independently."),
    )
    for title, details in checks:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(details)
    safety_checklist("centre")
    nav("Practise with the quiz", "Quiz")


def learning_centre():
    heading("Email Learning Centre", "Understand the scanner", "A short glossary for reading a Little Mail Desk result.")
    lessons = (
        ("Spam versus phishing", "Spam is unsolicited messaging. Phishing uses deception to get information or prompt an unsafe action. A message can be both."),
        ("TF-IDF", "TF-IDF turns recognised vocabulary into numeric features. Terms common throughout the training documents generally receive less weight."),
        ("Logistic Regression", "The fitted model adds an intercept to weighted features, then converts the score into a probability."),
        ("Spam probability", "The score estimates how closely the scanned text resembles examples the model learned to classify as spam. It does not establish safety."),
        ("Feature contributions", "Each active TF-IDF value multiplied by its learned coefficient contributes to spam log-odds. Positive values push toward Spam and negative values toward Ham."),
        ("False positives and false negatives", "A false positive flags a legitimate email. A false negative misses spam. Check sensitive messages independently in either case."),
    )
    for title, detail in lessons:
        with st.expander(title, expanded=title in ("Spam versus phishing", "Spam probability")):
            st.write(detail)
    nav("Open AI Insights", "AI Insights")


st.caption("Educational email screening. Use your email provider's security controls for ongoing protection.")
if s.page != "Mail Buddy":
    with st.container(key="buddy_shortcut"):
        nav("Ask Mail Buddy", "Mail Buddy", primary=True, key="buddy_shortcut_button")
record = s.selected
if s.page in ("Results", "AI Insights") and record is None:
    heading("Analysis", "Your next review starts here", "Scan an email to see the fitted verdict and feature contributions.")
    empty("No review selected", "Complete a scan or reopen a review from Scan History.")
elif s.page == "Results":
    results(record)
elif s.page == "AI Insights":
    insights(record)
else:
    {"Home": home, "Scan Email": composer, "Scan History": history, "Compare": compare, "Mail Buddy": mail_buddy, "About": about,
     "Playground": playground, "Analytics": analytics_page, "Quiz": quiz_page,
     "Safety Centre": safety_centre, "Learning Centre": learning_centre}[s.page]()
