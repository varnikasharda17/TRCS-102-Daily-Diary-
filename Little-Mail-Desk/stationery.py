"""Decorative stamps drawn as local line art."""
from html import escape

GLYPHS = {
    "scan": '<path d="M5 16l13-8 13 8v14H5zM9 19V5h18v14M13 10h10m-10 4h10M5 16l13 9 13-9"/>',
    "result": '<rect x="4" y="8" width="28" height="20" rx="3"/><path d="m5 10 13 9 13-9"/><circle cx="26" cy="26" r="7" fill="var(--sage)"/><path d="m23 26 2 2 4-4"/>',
    "shield": '<path d="M18 5c5 4 9 4 12 5v8c0 7-5 11-12 15-7-4-12-8-12-15v-8c3-1 7-1 12-5Z"/><path d="m13 19 4 4 7-8"/>',
    "insights": '<path d="M5 29h27M9 24v-6h4v6m4 0V9h4v15m4 0V14h4v10"/><path d="m23 6 3-1 3 1"/>',
    "buddy": '<rect x="5" y="11" width="26" height="18" rx="5"/><path d="m6 13 12 7 12-7m-15 4h.01m6 0h.01m-5 6q2 2 4 0M18 11V6m-2 0h4"/>',
    "analytics": '<path d="M6 5h24v26H6zM11 25h14m-12-4v-4m5 4v-8m5 8v-12"/><path d="M8 8h3m14 20h3"/>',
    "history": '<path d="M7 6h21v26H7zM11 6v26m4-20h9m-9 5h9m-9 5h7"/>',
    "pair": '<path d="M4 9h17v14H4zM16 14h17v14H16M5 10l8 6 7-6m-3 6 7 5 8-5"/>',
    "plane": '<path d="m4 15 28-9-9 25-5-12-14-4Zm14 4L32 6"/>',
    "book": '<path d="M18 10q-6-4-13-2v20q7-2 13 2 6-4 13-2V8q-7-2-13 2Zm0 0v20m-10-15 6 1m8 0 6-1"/>',
    "quiz": '<circle cx="18" cy="18" r="13"/><path d="M14 14a4 4 0 1 1 6 3c-2 1-2 2-2 4m0 4h.01"/>',
    "seal": '<circle cx="18" cy="18" r="13"/><path d="m18 9 2.7 5.5 6 .9-4.3 4.3 1 6L18 23l-5.4 2.7 1-6-4.3-4.3 6-.9Z"/>',
}
PAGE_STAMPS = {
    "Email scanner": ("scan", "blush"),
    "Smart email risk report": ("result", "sage"),
    "Decision explorer": ("insights", "lavender"),
    "Activity": ("history", "blush"),
    "Compare": ("pair", "lavender"),
    "Mail Buddy": ("buddy", "blush"),
    "About the project": ("seal", "gold"),
    "Sample Email Playground": ("plane", "blush"),
    "Security Analytics": ("analytics", "sage"),
    "Phishing Awareness Quiz": ("quiz", "gold"),
    "Email Safety Centre": ("shield", "sage"),
    "Email Learning Centre": ("book", "lavender"),
}


def stamp(motif, tone):
    return (f'<span class="paper-stamp stamp-{escape(tone)}" aria-hidden="true">'
            '<svg viewBox="0 0 36 36" fill="none" stroke="currentColor" stroke-width="1.45" '
            f'stroke-linecap="round" stroke-linejoin="round">{GLYPHS[motif]}</svg></span>')


def heading_stamp(section):
    return stamp(*PAGE_STAMPS.get(section, ("seal", "lavender")))
