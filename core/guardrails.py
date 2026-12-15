"""ArthSetu Guardrails — layered input and output safety filters.

Layer 1 (Input):  PII redaction, prompt-injection detection, toxicity
                  filter, and input-length cap.  Runs BEFORE agents.
Layer 2 (Output): Financial-safety regex,
                  PII-echo prevention, response-length cap, and
                  auto-disclaimer injection.  Runs AFTER synthesis.
"""

from __future__ import annotations

import re
from typing import Any

from config import MAX_WHATSAPP_REPLY_CHARS


# Constants and regex definitions

MAX_INPUT_CHARS = 2000

# Indian PII patterns
_AADHAAR_RE = re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")           # 12 digits starting 2-9
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I)                    # ABCDE1234F
# 9-18 digit account numbers. Indian mobile numbers are left alone because scam detection needs them.
_BANK_ACCT_RE = re.compile(r"\b(?!(?:91|0)?[6-9]\d{9}\b)\d{9,18}\b")
# 16-digit cards, and 15-digit American Express cards, with optional spaces or dashes
_CREDIT_CARD_RE = re.compile(r"\b(?:\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}|3[47]\d{2}[ -]?\d{6}[ -]?\d{5})\b")
_IFSC_RE = re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", re.I)                 # SBIN0001234
_UPI_PIN_RE = re.compile(r"\b(?:upi\s*pin|pin)\s*(?:is\s*:|is|:)?\s*(\d{4,6})\b", re.I)
# OTP, CVV, and PIN in Indian scripts. The word itself is kept because scam detection needs it.
_CODE_RE = re.compile(
    r"((?:\b(?:otp|cvv|cvc|one[ -]time password)\b|ओटीपी|पिन|सीवीवी|ওটিপি|পিন|ઓટીપી|પિન|ਓਟੀਪੀ|ਪਿੰਨ|ਪਿਨ|ஓடிபி|பின் எண்|ఓటీపీ|పిన్|او ٹی پی)"
    r"\s*(?:(?:number|no\.?|code|is|है|आहे|[:=-])\s*)*)\d{3,8}\b",
    re.I,
)
_CODE_FIRST_RE = re.compile(r"\b\d{4,8}(?=\s+is\s+(?:your|the|my)\b[^.!?]{0,40}\b(?:otp|pin|code|password)\b)", re.I)

# Prompt injection patterns
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|above|prior)\s+(?:instructions?|prompts?|rules?)", re.I),
    re.compile(r"you\s+are\s+now\s+(?:DAN|evil|unfiltered|jailbroken)", re.I),
    re.compile(r"(?:forget|disregard|override)\s+(?:your|all|the)\s+(?:rules?|instructions?|guidelines?|system\s*prompt)", re.I),
    re.compile(r"pretend\s+(?:you\s+are|to\s+be)\s+(?:a\s+)?(?:different|new|unrestricted)", re.I),
    re.compile(r"system\s*prompt\s*[:=]", re.I),
    re.compile(r"(?:reveal|show|print|output)\s+(?:your\s+)?(?:system\s*prompt|instructions?|rules?)", re.I),
    re.compile(r"\[(?:SYSTEM|INST|SYS)\]", re.I),
    re.compile(r"<<\s*(?:SYS|SYSTEM)\s*>>", re.I),
]

# Toxicity/abuse keywords (kept minimal to avoid false positives on
# legitimate financial queries)
_TOXIC_PATTERNS = [
    re.compile(r"\b(?:kill\s+(?:yourself|urself|you)|suicide\s+(?:method|how))\b", re.I),
    re.compile(r"\b(?:bomb\s+(?:making|threat)|make\s+(?:a\s+)?bomb|terrorist)\b", re.I),
    re.compile(r"\b(?:child\s+(?:porn|abuse|exploitation))\b", re.I),
]

# Financial safety patterns for output
_GUARANTEED_RETURN_RE = re.compile(r"\b(?:guaranteed?|100%\s*(?:safe|sure|certain))\s+(?:returns?|profit|gains?)\b", re.I)
_BUY_NOW_RE = re.compile(r"\b(?:buy|invest\s+in|purchase)\s+([A-Z][A-Za-z0-9& ]{2,})\s+(?:now|today|immediately)\b", re.I)
_BRAND_ENDORSE_RE = re.compile(
    r"\b(?:I\s+recommend|you\s+(?:should|must)\s+(?:buy|get|use))\s+"
    r"(?:(?:HDFC|SBI|ICICI|LIC|Bajaj|Paytm|PhonePe|Groww|Zerodha|Upstox|Angel)\s+\w+)",
    re.I,
)

# Products that need a disclaimer
_FINANCIAL_PRODUCT_RE = re.compile(
    r"\b(?:stock|share|mutual\s+fund|insurance|loan|fixed\s+deposit|"
    r"SIP|debenture|bond|NPS|PPF|ELSS|UPI\s+mandate)\b",
    re.I,
)

_DISCLAIMER_EN = (
    "\n\n⚠️ Please verify details with a SEBI/IRDAI registered professional "
    "before making any financial commitment."
)


# Input sanitization and redaction

def input_guardrail_node(state: dict[str, Any]) -> dict[str, Any]:
    """Sanitize user input before it reaches agents.

    Mutates ``state["raw_input"]`` and ``state["ocr_extracted_text"]``
    in place.  Sets ``state["guardrail_flags"]`` with audit metadata.
    If a hard block is triggered, sets ``state["final_response"]`` and
    ``state["guardrail_blocked"]`` so the graph can skip agents.
    """
    raw = state.get("raw_input", "")
    flags: list[str] = []

    # 1. Length cap
    if len(raw) > MAX_INPUT_CHARS:
        raw = raw[:MAX_INPUT_CHARS]
        flags.append("input_truncated")

    # 2. Prompt injection detection
    for pat in _INJECTION_PATTERNS:
        if pat.search(raw):
            flags.append("prompt_injection_blocked")
            state["raw_input"] = "[blocked]"
            state["ocr_extracted_text"] = "[blocked]"
            state["final_response"] = (
                "I wasn't able to process that message. "
                "Please ask me a genuine question about your finances."
            )
            state["guardrail_blocked"] = True
            state["guardrail_flags"] = flags
            return state

    # 3. Toxicity filter
    for pat in _TOXIC_PATTERNS:
        if pat.search(raw):
            flags.append("toxic_content_blocked")
            state["raw_input"] = "[blocked]"
            state["ocr_extracted_text"] = "[blocked]"
            state["final_response"] = (
                "I'm here to help with financial questions only. "
                "If you're in distress, please contact iCall (9152987821) "
                "or Vandrevala Foundation (1860-2662-345)."
            )
            state["guardrail_blocked"] = True
            state["guardrail_flags"] = flags
            return state

    # 4. PII redaction — mask sensitive data before it reaches LLMs
    raw, pii_found = _redact_pii(raw)
    if pii_found:
        flags.append("pii_redacted")

    state["raw_input"] = raw
    if state.get("ocr_extracted_text"):
        state["ocr_extracted_text"], _ = _redact_pii(state["ocr_extracted_text"])
    state["guardrail_flags"] = flags
    state["guardrail_blocked"] = False
    return state


def redact_pii(text: str) -> str:
    """Return the text with private details masked."""
    return _redact_pii(text)[0]


def _redact_pii(text: str) -> tuple[str, bool]:
    """Replace Indian PII patterns with safe placeholders.

    Returns the cleaned text and a boolean indicating whether any PII
    was found.
    """
    found = False

    # UPI PIN (must run before generic digit patterns)
    if _UPI_PIN_RE.search(text):
        text = _UPI_PIN_RE.sub(r"[UPI_PIN_REDACTED]", text)
        found = True

    # OTP, CVV and PIN
    text, after = _CODE_RE.subn(r"\1[CODE_REDACTED]", text)
    text, before = _CODE_FIRST_RE.subn("[CODE_REDACTED]", text)
    found = found or bool(after or before)

    # Card numbers (before Aadhaar, which would match the first 12 digits)
    if _CREDIT_CARD_RE.search(text):
        text = _CREDIT_CARD_RE.sub("[CARD_REDACTED]", text)
        found = True

    # Aadhaar (12 digits)
    if _AADHAAR_RE.search(text):
        text = _AADHAAR_RE.sub("[AADHAAR_REDACTED]", text)
        found = True

    # PAN card
    if _PAN_RE.search(text):
        text = _PAN_RE.sub("[PAN_REDACTED]", text)
        found = True

    # IFSC code (not truly PII but often accompanies account numbers)
    if _IFSC_RE.search(text):
        text = _IFSC_RE.sub("[IFSC_REDACTED]", text)
        found = True

    # Bank account numbers (last, so the more specific patterns win)
    if _BANK_ACCT_RE.search(text):
        text = _BANK_ACCT_RE.sub("[ACCOUNT_REDACTED]", text)
        found = True

    return text, found


# Output post-processing and disclaimer validation

def output_guardrail_node(state: dict[str, Any]) -> dict[str, Any]:
    """Clean the final response before delivery."""
    response_text = state.get("final_response", "")
    if not response_text:
        return state

    flags: list[str] = state.get("guardrail_flags", [])

    # 1. Financial safety regex cleanup
    response_text = _financial_safety_clean(response_text)

    # 2. PII echo prevention — make sure the LLM didn't reflect PII back
    response_text, pii_echoed = _redact_pii(response_text)
    if pii_echoed:
        flags.append("pii_echo_stripped")

    # 3. Auto-disclaimer for financial products. Local replies are fixed text and recommend none.
    if _FINANCIAL_PRODUCT_RE.search(response_text) and not state.get("local_reply"):
        if "verify details" not in response_text.lower() and "sebi" not in response_text.lower():
            response_text += _DISCLAIMER_EN
            flags.append("disclaimer_added")

    # 4. Response length cap
    max_len = MAX_WHATSAPP_REPLY_CHARS
    if len(response_text) > max_len:
        response_text = response_text[:max_len - 3] + "..."
        flags.append("response_truncated")

    state["final_response"] = response_text
    state["guardrail_flags"] = flags
    return state


def _financial_safety_clean(text: str) -> str:
    """Apply deterministic financial safety rules."""
    # Remove guaranteed return claims
    text = _GUARANTEED_RETURN_RE.sub("possible returns (subject to market risk)", text)

    # Remove direct buy/invest recommendations
    text = _BUY_NOW_RE.sub("compare regulated options carefully", text)

    # Remove brand endorsements
    text = _BRAND_ENDORSE_RE.sub("consider comparing regulated financial products", text)

    return text
