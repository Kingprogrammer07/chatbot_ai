"""Cheap rule-based intent classifier. No ML — fast + deterministic."""
from __future__ import annotations

import re
from enum import Enum


class Intent(str, Enum):
    GREETING = "greeting"
    THANKS = "thanks"
    GOODBYE = "goodbye"
    TRACKING = "tracking"
    QUESTION = "question"
    OTHER = "other"


GREETING_PATTERNS = re.compile(
    r"\b(salom|assalom|assalomu|alaykum|hi|hello|hey|hi there|"
    r"привет|здравствуй|здравствуйте|здорово|salomatmisiz)\b",
    re.IGNORECASE,
)
THANKS_PATTERNS = re.compile(
    r"\b(rahmat|tashakkur|спасибо|благодарю|thanks|thank you)\b",
    re.IGNORECASE,
)
GOODBYE_PATTERNS = re.compile(
    r"\b(xayr|xayrlashamiz|до свидания|пока|bye|goodbye|see you)\b",
    re.IGNORECASE,
)
# Tracking codes typically alphanumeric, 8-30 chars, no spaces.
TRACKING_CODE_RE = re.compile(r"\b[A-Z0-9]{8,30}\b")
TRACKING_KEYWORDS_RE = re.compile(
    r"\b(track|trek|трек|tracking|kuzat|jo['‘`]natma|посылка|tracking code|посылк)\b",
    re.IGNORECASE,
)


class IntentClassifier:
    def classify(self, text: str, *, extra_keywords: list[str] | None = None) -> Intent:
        if not text or not text.strip():
            return Intent.OTHER
        t = text.strip()

        if extra_keywords:
            joined = "|".join(re.escape(k) for k in extra_keywords if k)
            if joined and re.search(rf"\b({joined})\b", t, re.IGNORECASE):
                return Intent.TRACKING

        if TRACKING_KEYWORDS_RE.search(t) or (
            TRACKING_CODE_RE.search(t.upper()) and len(t.split()) <= 3
        ):
            return Intent.TRACKING
        if GREETING_PATTERNS.search(t):
            return Intent.GREETING
        if THANKS_PATTERNS.search(t):
            return Intent.THANKS
        if GOODBYE_PATTERNS.search(t):
            return Intent.GOODBYE
        if "?" in t or len(t.split()) > 2:
            return Intent.QUESTION
        return Intent.OTHER
