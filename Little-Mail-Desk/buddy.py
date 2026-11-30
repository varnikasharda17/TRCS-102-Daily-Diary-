"""Deterministic, local email assistance for Little Mail Desk."""
from dataclasses import dataclass
from difflib import get_close_matches
import re

from presentation import next_action, status, supporting_features

CHECKLIST = (
    "Check the full sender address and verify unexpected requests separately.",
    "Open the organisation's official site independently instead of following an unfamiliar link.",
    "Confirm that you expected the attachment before opening it.",
    "Report suspicious messages using your mail provider or IT help desk.",
)
SOURCE = "https://www.cisa.gov/sites/default/files/2024-09/Secure-Our-World-Phishing-Tip-Sheet.pdf"

INTENTS = (
    ("personal", r"\b(personal information|personal details|sensitive data|date of birth|government id)\b"),
    ("draft", r"\b(draft|compose|write|suggest|generate)\b.*\b(reply|response|acknowledg\w*|confirmation)\b|\bwhat (should|can|could) i (reply|say|write)\b|\bappropriate reply\b|\bhelp me (reply|respond)\b"),
    ("reply", r"\b(should|can|could|do) i (reply|respond|answer)\b|\b(is it|would it be) safe to (reply|respond)\b|\breply to (this|it|them)\b"),
    ("warnings", r"\b(suspicious|warning|red.flag|risk)\b.*\b(words?|signs?|cues?|flags?|indicators?)\b|\bwhat\b.*\b(looks?|seems?) suspicious\b"),
    ("explain", r"\bexplain\b.*\b(result|scan|verdict|simple words)\b|^explain$|\bwhy\b.*\b(marked|flagged|classif\w*|predict\w*|spam|ham)\b"),
    ("next", r"\bwhat (should|can|do) i do\b|\bnext (step|action)\b|\bwhat now\b"),
    ("link", r"\b(click|follow|visit|open|safe|trust)\b.*\b(link|url)\b|\b(suspicious|unknown) links?\b"),
    ("attachment", r"\b(attach\w*|macro|download)\b"),
    ("trust", r"\bfake senders?\b|\btrust\b.*\b(sender|email|message|it|this)\b|\b(sender|email)\b.*\b(legit\w*|trustworthy|authentic)\b"),
    ("safety", r"\b(safe|scam|legit\w*|dangerous|fraud)\b|\bshould i open\b"),
    ("probability", r"\b(probabilit\w*|confidence|score)\b|%"),
)
GUIDANCE = (
    (r"\b(otp|verification code|one.time password)\b", "A one-time code is for a sign-in or transaction you initiated. Keep it private, including when someone claiming to be support asks for it."),
    (r"\bspoof\w*\b", "Spoofing makes a message appear to come from someone else. Compare the full address with a contact you know and verify sensitive requests independently. A displayed address alone does not authenticate a sender."),
    (r"\bphish\w*\b", "Spam is unsolicited messaging. Phishing uses deception to obtain information or prompt an unsafe action. The two can overlap. Check for impersonation, pressure and unexpected requests."),
    (r"\b(protect\w*|mfa|password|account security)\b", "Use a unique password and enable multifactor authentication. Use a password manager to keep credentials unique and open account settings directly."),
    (r"\btf[\s-]*idf\b|\bvector\w*\b", "TF-IDF represents terms as numbers. A term's weight reflects its presence in the message and how common it was across the training documents."),
    (r"\b(logistic|coefficient|intercept|log.odds)\b", "Logistic Regression adds its baseline intercept to the weighted contributions of active terms. It maps that total log-odds score to spam probability."),
    (r"\bspam\b", "Spam is unsolicited messaging. Little Mail Desk estimates whether the subject and body resemble spam using its fitted model."),
)
SUGGESTIONS = ("What is phishing?", "What does spam probability mean?", "How do I recognise spoofing?", "Should I click an unknown link?")
PROBABILITY = "Spam probability is the fitted model's estimate from the scanned subject and body. It cannot authenticate a sender or establish whether a link or attachment is safe."
MISSING = "No scan is attached. Scan an email or open a result and choose Ask Mail Buddy about this scan."
PRIVATE = "Keep passwords, verification codes, payment details and confidential information out of replies."
FALLBACK = "I can help with email safety, links, attachments, scan explanations and replies. What would you like to check?"
REQUEST_CUES = (
    (r"\b(?:send|share|provide|enter|reply with)\b[^.!?\n]{0,100}\b(?:date of birth|government id|personal information|social security number|passport number)\b",
     "Wording that requests personal information"),
    (r"\b(?:send|share|provide|enter|confirm|reply with)\b[^.!?\n]{0,80}\b(?:otp|verification code|password|one.time code)\b",
     "Wording that asks for a password or verification code"),
    (r"\b(?:pay now|pay a fee|send (?:a )?payment|wire transfer|transfer (?:the )?money|send (?:a )?deposit)\b",
     "Payment or transfer wording"),
)


@dataclass(frozen=True)
class Response:
    text: str
    intent: str
    draft: str = ""


def scan_context(record):
    body = record.get("body") or ""
    combined = " ".join((record.get("subject") or "", body))
    summary = record.get("summary", {})
    structure = record.get("structure", {})
    matches = {word for item in record["categories"] for word in item["hits"]}
    matches.update(record.get("keywords", ()))
    cues = tuple(label for pattern, label in REQUEST_CUES if re.search(pattern, combined, re.I))
    return {
        "verdict": "Spam" if record["spam"] else "Ham",
        "status": status(record),
        "probability": record["risk"],
        "terms": tuple(supporting_features(record)),
        "categories": tuple(item["name"] for item in record["categories"] if item["count"]),
        "matches": tuple(sorted(matches)),
        "signals": tuple(record.get("signals", ())),
        "request_cues": cues,
        "links": summary.get("links"),
        "attachment": structure.get("Attachment Reference"),
        "body_available": bool(body.strip()),
        "sender_available": bool((record.get("sender") or "").strip() or re.search(r"(?im)^from:[ \t]*\S", body)),
        "topic": draft_topic(combined),
        "action": next_action(record),
    }


def draft_topic(text):
    if re.search(r"\b(internship|job offer|job application|recruit\w*|interview|vacancy|position)\b", text, re.I):
        return "job"
    if re.search(r"\b(meeting|appointment|call invitation)\b", text, re.I):
        return "meeting"
    if re.search(r"\b(assessment|exam|class timetable)\b", text, re.I):
        return "academic"
    return "general"


def suggestions(context):
    if not context:
        return SUGGESTIONS
    evidence = "Should I click the link?" if context.get("links") else "What are the warning signs?"
    questions = ("Explain this result", "Should I reply?", evidence, "Draft a professional reply")
    if context["verdict"] == "Spam":
        return (*questions, "Why was this marked as spam?")
    return questions


INTENT_KEYWORDS = (
    "phishing", "attachment", "suspicious", "probability", "professional",
    "explain", "verification", "account", "sender",
)


def correct_keywords(question):
    def replace(match):
        word = match.group()
        if word in INTENT_KEYWORDS:
            return word
        replacements = get_close_matches(word, INTENT_KEYWORDS, n=1, cutoff=0.86)
        return replacements[0] if replacements else word

    return re.sub(r"\b[a-z]{5,}\b", replace, question)


def detect_intent(question, previous=""):
    if re.fullmatch(r"(and )?(why|why is that|why not|explain that|what about it)", question):
        return previous if previous in {"reply", "link", "attachment", "trust", "safety", "warnings", "next"} else "explain"
    if re.fullmatch(r"(make it |more )?(professional|polite|shorter|formal)|polite refusal|request clarification|meeting confirmation|general acknowledgement", question):
        return "draft"
    for intent, pattern in INTENTS:
        if re.search(pattern, question):
            return intent
    return ""


def model_line(context):
    return f'The fitted model predicted {context["verdict"]} with {context["probability"]:.1f}% spam probability.'


def limitations(context):
    missing = []
    if not context.get("sender_available"):
        missing.append("sender address")
    if not context.get("body_available"):
        missing.append("email body")
    return (" The " + " and ".join(missing) + " was unavailable for this assessment." if len(missing) == 1
            else " The sender address and email body were unavailable for this assessment." if missing else "")


def evidence(context):
    matches = context.get("matches", ())
    signals = context.get("signals", ())
    parts = []
    if matches:
        parts.append("Matched rule phrases: " + ", ".join(matches) + ".")
    if signals:
        parts.append("Other text cues: " + ", ".join(signals) + ".")
    if context.get("request_cues"):
        parts.append("Request patterns: " + ", ".join(context["request_cues"]) + ".")
    if context.get("links"):
        parts.append(f'Links detected in the scanned text: {context["links"]}. Destinations were not checked.')
    if context.get("attachment"):
        parts.append("The text references an attachment. No file was inspected for malware.")
    if not parts:
        parts.append("No listed warning phrases, link or attachment cues were detected in the scanned text.")
    return " ".join(parts)


def needs_verification(context):
    return context["status"] != "Safe" or bool(context.get("request_cues"))


def reply_advice(context):
    if not context:
        return MISSING + " Before replying, verify the sender and whether you expected the request. " + PRIVATE
    if needs_verification(context):
        advice = "Hold off replying to this message. If the request could be legitimate, verify it through a contact method you already trust."
    else:
        advice = "If you expected the message and recognise the sender through a trusted channel, a brief reply may be reasonable. The scan alone cannot establish that."
    return f"{model_line(context)} {advice} {PRIVATE} To judge further, check what the sender asks you to do and whether you expected it." + limitations(context)


def compose_reply(question, context):
    if context and needs_verification(context):
        caution = "Hold off replying to the original email. Use this draft only through an independently verified channel."
    else:
        caution = "Review the draft and verify the recipient before sending."
    has_body = bool(context and context.get("body_available"))
    topic = context.get("topic", "general") if has_body else "general"
    if re.search(r"\b(internship|job|interview)\b", question):
        topic = "job"
    elif re.search(r"\bmeeting\b", question):
        topic = "meeting"
    if re.search(r"\b(refus\w*|declin\w*|turn down)\b", question):
        line = "Thank you for reaching out. I appreciate the offer, but I will have to decline at this time."
    elif re.search(r"\b(clarif\w*|more details)\b", question):
        line = "Thank you for your message. Could you clarify what you need from me and when you need it?"
    elif re.search(r"\backnowledg\w*\b", question):
        line = "Thank you for your message. I confirm that I received it and will review the details."
    elif "polite and brief" in question:
        line = "Thank you for the update. I appreciate you letting me know."
    elif topic == "job":
        line = "Thank you for getting in touch about the opportunity. Could you share the role details and the next steps through your official recruitment channel?"
    elif topic == "meeting":
        line = "Thank you for the invitation. I can attend on [date] at [time]. Please let me know if the agenda or location changes."
    elif topic == "academic":
        line = "Thank you for sharing the assessment information. I will review the schedule and let you know if I have any questions."
    else:
        line = "Thank you for your message. I will review the details and follow up if I need any clarification."
    if has_body:
        label = "Suggested reply based on the message topic. "
    else:
        label = "General reply template. Paste or scan the original email if you want a more specific draft. "
    return Response(label + caution + (limitations(context) if context else ""), "draft",
                    f"Hello [Name],\n\n{line}\n\nBest regards,\n[Your name]")


def respond(question, context=None, previous=""):
    question = re.sub(r"\s+", " ", question.casefold().strip(" ?!.\t\n"))
    if not question:
        return Response("", "")
    question = correct_keywords(question)
    intent = detect_intent(question, previous)
    # Explicit educational questions take priority over broad safety wording.
    if re.match(r"^(what (is|are)|how (does|do|can))\b", question) and intent in {"", "safety"}:
        for pattern, text in GUIDANCE:
            if re.search(pattern, question):
                return Response(text, "education")
    if intent == "personal":
        if not context:
            return Response(MISSING + " " + PRIVATE, intent)
        findings = [cue for cue in context.get("request_cues", ()) if "personal information" in cue or "password" in cue]
        text = "Detected: " + ", ".join(findings) + "." if findings else "No listed personal-information request pattern matched the scanned text."
        return Response(text + " " + PRIVATE + limitations(context), intent)
    if intent == "draft":
        return compose_reply(question, context)
    if intent == "reply":
        return Response(reply_advice(context), intent)
    if intent == "probability":
        number = re.search(r"\b(\d+(?:\.\d+)?)\s*%", question)
        prefix = f"{number.group(1)}% is the score in your question. " if number else ""
        return Response(prefix + PROBABILITY + (" " + model_line(context) if context else ""), intent)
    if intent in {"link", "attachment"}:
        linked = intent == "link"
        advice = CHECKLIST[1 if linked else 2]
        if linked:
            advice += " Use a trusted bookmark or the organisation's official address."
        else:
            advice += " Confirm unexpected files through another channel before opening."
        details = evidence(context) if context else "I do not have scan evidence about that item."
        return Response(advice + " " + details, intent)
    if intent in {"explain", "warnings", "next", "safety", "trust"}:
        if not context:
            return Response(MISSING + " " + CHECKLIST[0], intent)
        if intent == "explain":
            terms = ", ".join(context["terms"]) or "none in the verdict's direction"
            categories = ", ".join(context["categories"]) or "none matched"
            text = f"{model_line(context)} Learned terms supporting the prediction: {terms}. Rule-based categories: {categories}. {PROBABILITY} {context['action']}"
        elif intent == "warnings":
            text = evidence(context) + " Rule matches flag wording for review. The classifier uses separate learned features."
        elif intent == "next":
            text = context["action"] + " " + PRIVATE
            if needs_verification(context):
                text += " If you suspect phishing, report it using your email provider's reporting feature."
        elif intent == "trust":
            text = ("Verify this sender through a known address or phone number. The From field can be spoofed, "
                    "and this app has no email authentication results. " + model_line(context))
        else:
            text = model_line(context) + " A text scan cannot verify sender identity or guarantee safety. " + CHECKLIST[0] + " " + evidence(context)
        return Response(text + limitations(context), intent)
    for pattern, text in GUIDANCE:
        if re.search(pattern, question):
            return Response(text, "education")
    return Response(FALLBACK, "")


def answer(question, context=None):
    return respond(question, context).text
