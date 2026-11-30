"""Shared presentation rules, local artwork and dashboard rendering."""
from collections import Counter
from base64 import b64encode
from html import escape
import re
from textwrap import shorten


PALETTES = {
    False: "#fff8f6 #fffaf8 #f7edf2 #392b37 #655165 #c9b6c9 #803e5b #fff8f6 #f4dde6 #dce7d9 #f5ebd2 #e9dff1 #647d62 #836127 #fffaf8 #44274218",
    True: "#251d28 #342939 #403347 #fff2ed #d9c4d8 #765f76 #f2b8cf #362333 #533448 #354638 #493a2d #46354f #bfd3b8 #efd399 #382b3d #08030860",
}
TOKENS = "bg paper field ink muted line accent on-accent blush sage gold lavender green amber panel shadow".split()
THEME_SURFACES = {
    False: ("#fbf5f8", "#ffffff", "#f3eef4", "#655467", "#765c73", "#fffdfb"),
    True: ("#2b232d", "#19151c", "#241d27", "#e4d2df", "#aa8da6", "#3a303c"),
}
SURFACE_TOKENS = "sidebar scan-panel code-panel secondary control-border button-bg".split()

# The stationery illustration is built from local CSS shapes so it follows both palettes.
ILLUSTRATION = """
<div class="postcard-art" aria-hidden="true">
  <svg viewBox="0 0 350 220" fill="none">
    <path d="M32 58c39 47 56-32 99-27s24 39 47 48" stroke="var(--accent)" stroke-dasharray="4 7" opacity=".55"/>
    <path d="m22 45 47-24-21 36-8-14-18 2Zm18-2 29-22" fill="var(--lavender)" stroke="var(--accent)" stroke-linejoin="round"/>
    <g transform="rotate(-9 178 100)">
      <rect x="97" y="34" width="166" height="119" rx="13" fill="var(--paper)" stroke="var(--control-border)"/>
      <path d="M115 60h75m-75 15h61m-61 15h87" stroke="var(--line)" stroke-width="2" stroke-linecap="round"/>
      <rect x="222" y="48" width="25" height="31" rx="3" fill="var(--sage)" stroke="var(--control-border)" stroke-dasharray="2 2"/>
    </g>
    <path d="m72 112 104-62 111 62v72a12 12 0 0 1-12 12H84a12 12 0 0 1-12-12Z" fill="var(--lavender)" stroke="var(--accent)"/>
    <path d="m72 111 104 57 111-57v73a12 12 0 0 1-12 12H84a12 12 0 0 1-12-12Z" fill="var(--blush)" stroke="var(--accent)"/>
    <path d="m76 187 100-49 107 49" stroke="var(--accent)" opacity=".65"/>
    <circle cx="178" cy="144" r="19" fill="var(--accent)"/>
    <path d="M178 134c4 3 7 4 10 4v5c0 5-4 9-10 12-6-3-10-7-10-12v-5c3 0 6-1 10-4Z" stroke="var(--on-accent)" stroke-width="1.8"/>
    <path d="m174 144 3 3 6-6" stroke="var(--on-accent)" stroke-width="1.8" stroke-linecap="round"/>
    <path d="M303 51v20m-10-10h20m9 28v10m-5-5h10M43 160v14m-7-7h14" stroke="var(--accent)" stroke-linecap="round" opacity=".62"/>
  </svg>
</div>
"""

SAMPLES = {
    "Safe | Lunch plans": ("classmate@example.org", "Lunch tomorrow",
                           "Hi, can we meet for lunch tomorrow? Let me know if you are available after class. Thanks."),
    "Spam | Prize alert": ("rewards@example.org", "Prize notification",
                           "Congratulations! You won a FREE prize. Claim your cash reward now! Text WIN today."),
    "Promotional | Weekend offer": ("offers@example.org", "Weekend offers",
                                    "Our spring sale is open. Subscribe now for a limited time discount and free delivery."),
    "Suspicious | Account review": ("alerts@example.org", "Account review",
                                    "Urgent: your account will be suspended. Click here to verify your account and update your payment."),
}

CATEGORY_CONTEXT = {
    "Promotional": "Offers and prizes may indicate unsolicited marketing.",
    "Phishing": "Account or credential requests deserve independent verification.",
    "Malware": "Download or macro language can accompany unsafe files.",
    "Attachment Risk": "Unexpected file references deserve closer review.",
    "Social Engineering": "Urgency or pressure can prompt a rushed decision.",
}


def styles(dark, css_file):
    values = dict(zip(TOKENS, PALETTES[dark].split()))
    values.update(zip(SURFACE_TOKENS, THEME_SURFACES[dark]))
    variables = "".join(f"--{key}:{value};" for key, value in values.items())
    scheme = "dark" if dark else "light"
    tile = css_file.with_name(f"wallpaper-{'plum' if dark else 'ivory'}.png")
    encoded = b64encode(tile.read_bytes()).decode("ascii")
    logo = b64encode(css_file.with_name("logo.svg").read_bytes()).decode("ascii")
    palette = (f'{variables}color-scheme:{scheme};--wallpaper:url("data:image/png;base64,{encoded}");'
               f'--brand-image:url("data:image/svg+xml;base64,{logo}");')
    return f'<style>:root{{{palette}}}' + css_file.read_text(encoding="utf-8") + "</style>"


def cue_count(record):
    matches = set(record["keywords"])
    for category in record["categories"]:
        matches.update(category["hits"])
    return len(matches) + len(record["signals"])


def status(record):
    if record["spam"]:
        return "Spam"
    return "Suspicious" if cue_count(record) else "Safe"


def next_action(record):
    if status(record) != "Safe":
        return "Pause before opening links or files. Verify the request using a contact method you already trust."
    return "Few listed wording cues were found. Check the sender and confirm any unexpected request before replying."


def badge(record):
    label = status(record)
    return f'<span class="status {label.lower()}">{label}</span>'


def reader(sender, subject, body):
    return (
        '<section class="reader"><div class="reader-head"><span class="mailmark" aria-hidden="true"></span>'
        f'<div><strong>{escape(subject or "Untitled message")}</strong>'
        f'<p>From {escape(sender or "unspecified sender")}</p></div></div>'
        f'<div class="reader-body">{escape(body or "Add a message to see its preview.")}</div></section>'
    )


def probability(label, width, tone, display=None):
    display = display or f"{width:.1f}%"
    return (f'<div class="score"><div><span>{escape(label)}</span><strong>{escape(display)}</strong></div>'
            f'<div class="track" aria-hidden="true"><i class="{tone}" style="width:{min(max(width, 0), 100):.2f}%"></i></div></div>')


def distribution(counts):
    total = sum(counts.values())
    if not total:
        return '<div class="chart-empty"><div></div><p>Complete a scan to see the session distribution.</p></div>'
    safe = counts["Safe"] / total * 100
    suspicious = counts["Suspicious"] / total * 100 + safe
    legend = "".join(
        f'<div><i class="{name.lower()}"></i><span>{name}</span><strong>{counts[name]}</strong></div>'
        for name in ("Safe", "Suspicious", "Spam")
    )
    return (f'<div class="distribution"><div class="donut" style="--safe-end:{safe:.2f}%;--sus-end:{suspicious:.2f}%">'
            f'<span>{total}<small>scans</small></span></div><div class="legend">{legend}</div></div>')


def timeline(records):
    if not records:
        return ""
    counts = Counter(record["time"][:10] for record in records)
    days = sorted(counts)[-7:]
    peak = max(counts.values())
    columns = "".join(f'<div><strong>{counts[day]}</strong><i style="height:{counts[day] / peak * 38:.2f}px"></i>'
                      f'<small>{day[5:]}</small></div>' for day in days)
    return '<div class="trend"><strong>Scans by active date</strong><div>' + columns + '</div></div>'


def review_title(record):
    subject = record["subject"].strip()
    if not subject:
        match = re.search(r"^[ \t]*subject[ \t]*:[ \t]*([^\r\n]+)", record["body"], re.I | re.M)
        subject = match.group(1).strip() if match else ""
    if not subject:
        lines = [line.strip() for line in record["body"].splitlines() if line.strip()]
        content = [line for line in lines if not re.match(r"^(from|to|date|sent|cc)\s*:", line, re.I)]
        subject = " ".join(content[:2]) or "Untitled message"
    return shorten(subject, width=85, placeholder="...")


def supporting_features(record, limit=4):
    return [word for word, value in record["features"]
            if (value > 0 if record["spam"] else value < 0)][:limit]


def explain_prediction(record):
    label = "Spam" if record["spam"] else "Ham"
    terms = supporting_features(record)
    reason = ("Learned terms that supported the verdict: " + ", ".join(terms) + "."
              if terms else "The model baseline helped determine the result.")
    return f"The model predicted {label} with {record['risk']:.1f}% spam probability. {reason}"


def wording_cues(record):
    return set(record["keywords"]) | set(record["signals"]) | {
        word for category in record["categories"] for word in category["hits"]
    }
