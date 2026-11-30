"""Educational fixtures and local-only structural URL analysis."""
from collections import Counter
from dataclasses import dataclass
from ipaddress import ip_address
import re
from urllib.parse import urlsplit

from presentation import status, wording_cues


@dataclass(frozen=True)
class Sample:
    subject: str
    sender: str
    body: str
    category: str
    lesson: str
    action: str


SAMPLES = (
    Sample("Lottery prize notification", "prizes@draw.example",
           "Congratulations! You have won a cash prize in a draw you never entered. Reply today and pay a processing fee to claim it.",
           "Scam", "An unexpected prize and a fee to release it are warning signs.", "Do not send money. Report the message."),
    Sample("Urgent bank security alert", "alerts@bank-review.example",
           "Your account will be suspended today. Click here: https://bank-review.example/check to verify your account and enter your password.",
           "Phishing", "The message combines urgency with a request for credentials.", "Use your bank's official app or contact number."),
    Sample("Remote internship offer", "recruitment@quick-job.example",
           "You have been selected for a remote internship without an interview. Send a deposit today to reserve your equipment.",
           "Scam", "A job offer without an interview that asks for a deposit warrants verification.", "Check with the employer independently before paying."),
    Sample("Weekend stationery sale", "news@stationery.example",
           "Our weekly catalogue is here. Save 20 percent on notebooks through Sunday. You are receiving this as a subscriber.",
           "Marketing", "A discount and a stated subscription suggest a marketing message in this exercise.", "Review your subscription if the message is unwanted."),
    Sample("Internal assessment schedule", "office@college.example",
           "Dear students, the assessment schedule has been posted on the college portal.\n\nPlease review your course timetable before Monday.\n\nRegards,\nDepartment Office",
           "Routine", "This scenario gives a routine academic update and asks for no credentials or payment.", "Confirm the schedule in the college portal."),
    Sample("Password reset request received", "accounts@campus.example",
           "We received the password reset you requested for your campus account. If you did not request this, open account settings from your usual campus portal.",
           "Routine", "In this exercise the user initiated the reset. The message does not ask for a password or code by reply.", "If you did not initiate the reset, check account activity directly."),
    Sample("Parcel delivery attempt", "dispatch@parcel-status.example",
           "Delivery failed. Pay a fee now to schedule another attempt: https://192.0.2.50/parcel",
           "Scam", "An unexpected payment request and an address using an IP warrant further review.", "Look up the parcel through the courier's official site."),
    Sample("Update your student profile", "support@profile-check.example",
           "Your profile will be closed today. Reply with your full date of birth and government ID to keep access.",
           "Phishing", "The message uses a deadline to request sensitive personal information by email.", "Verify through the student portal and keep the information private."),
    Sample("Project discussion invitation", "coordinator@studio.example",
           "Hello team, can we meet on Thursday to review the project outline? Please let me know which time works for you.",
           "Routine", "The message proposes a normal meeting. Verify unexpected calendar requests independently.", "Reply through your usual team channel if you recognise the sender."),
    Sample("Dinner plans this weekend", "friend@personal.example",
           "Hi, are you coming to dinner on Saturday? I can bring dessert. Let me know if you have other plans.",
           "Routine", "Ordinary coordination with no payment, credential or link request.", "Check the sender if this contact looks unfamiliar."),
    Sample("Updated payment instructions", "billing@invoice-update.example",
           "Our bank account has changed. Please wire transfer the outstanding balance today using our new payment instructions.",
           "Scam", "A change of bank details combined with a deadline is a payment verification cue.", "Confirm using a known contact before you transfer funds."),
)
CATEGORIES = ("Scam", "Phishing", "Marketing", "Routine")
SHORTENERS = {"bit.ly", "t.co", "tinyurl.com", "is.gd", "ow.ly", "buff.ly", "cutt.ly"}
URL = re.compile(r"""(?:https?://|www\.)[^\s<>"'\[\]]+""", re.I)
# A text-only scan can recover a destination when it appears explicitly in Markdown syntax.
MARKDOWN_LINK = re.compile(r"\[([^\]\r\n]+)\]\((https?://[^\s)]+)\)", re.I)


def split_url(value):
    return urlsplit(value if "://" in value else "https://" + value)


def analyze_links(text):
    destinations = {}
    for match in URL.finditer(text):
        value = match.group().rstrip(".,;:!?)}")
        destinations.setdefault(value, set())
    for match in MARKDOWN_LINK.finditer(text):
        label, target = match.groups()
        visible = URL.search(label)
        if visible:
            try:
                if split_url(visible.group()).hostname != split_url(target).hostname:
                    destinations.setdefault(target, set()).add("Displayed URL host differs from destination host")
            except ValueError:
                continue
    entries = []
    for address, flags in destinations.items():
        try:
            parsed = split_url(address)
            host = (parsed.hostname or "").lower().rstrip(".")
            if not host:
                raise ValueError("No host")
            try:
                ip_address(host)
            except ValueError:
                pass
            else:
                flags.add("IP address used as host")
            if host in SHORTENERS or host.removeprefix("www.") in SHORTENERS:
                flags.add("Known link shortener")
            if parsed.username is not None:
                flags.add("URL contains user-information before the host")
            if any(part.startswith("xn--") for part in host.split(".")):
                flags.add("Host contains an encoded international domain label")
            if parsed.scheme == "http":
                flags.add("HTTP without TLS")
        except ValueError:
            flags.add("URL could not be parsed")
        entries.append((address, tuple(sorted(flags))))
    return entries


def review_risk(record, links):
    if record["risk"] >= 75:
        return "High"
    if record["spam"] or wording_cues(record) or any(flags for _, flags in links):
        return "Medium"
    return "Low"


def analytics(records):
    counts = Counter(status(record) for record in records)
    cues = Counter(cue for record in records for cue in wording_cues(record))
    average = sum(record["risk"] for record in records) / len(records) if records else None
    ranked = sorted(cues.items(), key=lambda entry: (-entry[1], entry[0]))
    return counts, average, ranked
