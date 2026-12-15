"""Sutradhar orchestrator agent."""

from __future__ import annotations

import json
from typing import Any

from config import DEFAULT_LANGUAGE, LANGUAGE_MAP, SUTRADHAR_MODEL
from core.llm import call_llm, format_user_persona
from core.replies import build_reply, detect_language, has_any, is_about_a_loan, normalise, read_monthly_amounts


INTENT_LABELS = [
    "scam_check",
    "document",
    "decode",
    "plan",
    "scheme",
    "budget",
    "fasal",
    "income_flex",
    "score",
    "habit",
    "nudge",
    "paisa_padhai",
    "myth",
    "saaf_bolna",
    "pwa_link",
    "general",
]
EMOTION_LABELS = ["calm", "stressed", "urgent", "curious"]

# Checked in order. Latin words must match whole words; other scripts match inside words, because endings change.
INTENT_KEYWORDS = [
    ("scam_check", [
        "otp", "upi pin", "kyc", "fraud", "scam", "fake", "lottery", "refund", "link", "ओटीपी", "धोखा", "फसवणूक", "फ्रॉड", "पिन", "लिंक", "लॉटरी",
        "ওটিপি", "প্রতারণা", "লটারি", "লিঙ্ক", "ઓટીપી", "છેતરપિંડી", "લોટરી", "લિંક", "ਓਟੀਪੀ", "ਧੋਖਾ", "ਲਾਟਰੀ", "ਲਿੰਕ",
        "ஓடிபி", "மோசடி", "லாட்டரி", "லிங்க்", "ఓటీపీ", "మోసం", "లాటరీ", "లింక్", "دھوکہ", "دھوکا", "فراڈ", "لاٹری", "لنک",
    ]),
    ("document", [
        "policy", "agreement", "statement", "form 16", "document", "pdf", "decode", "दस्तावेज", "दस्तऐवज", "कागजात", "कागदपत्र", "पॉलिसी",
        "দলিল", "নথি", "દસ્તાવેજ", "ਦਸਤਾਵੇਜ਼", "ஆவண", "పత్రం", "పత్రాలు", "دستاویز",
    ]),
    ("scheme", [
        "scheme", "yojana", "subsidy", "pm kisan", "pension", "benefit", "योजना", "सब्सिडी", "पेंशन", "पेन्शन", "सहायता", "सरकारी", "अनुदान",
        "প্রকল্প", "যোজনা", "ভর্তুকি", "પેન્શન", "યોજના", "સબસિડી", "ਯੋਜਨਾ", "ਸਕੀਮ", "ਸਬਸਿਡੀ", "திட்ட", "மானிய", "பென்ஷன்",
        "పథక", "సబ్సిడీ", "పెన్షన్", "اسکیم", "یوجنا", "سبسڈی", "پنشن",
    ]),
    ("budget", [
        "budget", "expense", "spend", "save", "saving", "बजट", "बजेट", "खर्च", "बचत", "বাজেট", "খরচ", "সঞ্চয়", "બજેટ", "ખર્ચ", "બચત",
        "ਬਜਟ", "ਖਰਚ", "ਬੱਚਤ", "பட்ஜெட்", "செலவ", "சேமி", "బడ్జెట్", "ఖర్చు", "పొదుపు", "بجٹ", "خرچ", "بچت",
    ]),
    ("fasal", [
        "fasal", "crop", "kisan", "farmer", "harvest", "फसल", "किसान", "खेती", "पीक", "शेतकरी", "शेती", "কৃষক", "ফসল", "ખેડૂત", "પાક",
        "ਕਿਸਾਨ", "ਫ਼ਸਲ", "ਫਸਲ", "விவசாய", "பயிர்", "రైతు", "పంట", "کسان", "فصل",
    ]),
    ("income_flex", ["gig", "daily wage", "variable income", "irregular income", "दिहाड़ी", "मजदूरी", "मजुरी"]),
    ("score", ["score", "arth score", "health", "स्कोर", "স্কোর", "સ્કોર", "ਸਕੋਰ", "ஸ்கோர்", "స్కోర్", "اسکور"]),
    ("habit", ["habit", "nudge", "remind", "याद"]),
    ("paisa_padhai", ["learn", "explain", "samjhao", "what is", "समझाओ", "सिखाओ"]),
    ("myth", ["myth", "true or false", "sach", "अफवाह", "सच"]),
    ("pwa_link", ["pwa", "app", "show me the pwa"]),
]


SYSTEM_PROMPT_CLASS = f"""
You are Sutradhar, the orchestrator of ArthSetu, India's AI financial guardian.
Detect language, classify intent from {INTENT_LABELS}, and detect emotional register from {EMOTION_LABELS}.
Return only valid JSON.
"""


def sutradhar_node(state: dict[str, Any]) -> dict[str, Any]:
    """Classify the user message and synthesize final response after agents run."""
    raw = state.get("raw_input", "")
    detected_lang = _detect_language(raw, state.get("language"))
    agent_outputs = state.get("agent_outputs", {})
    profile = state.get("user_profile", {})

    if not state.get("intent"):
        classification = _classify_with_llm(raw, detected_lang, profile) or _classify_locally(raw, detected_lang)
        state["language"] = classification["language"]
        state["intent"] = classification["intent"]
        state["emotional_register"] = classification["emotional_register"]

    if state.get("intent") == "pwa_link":
        from config import FRONTEND_ORIGIN
        lang = state.get("language", "en")
        msg = (
            f"अर्थसेतू ॲप येथे वापरा:\n{FRONTEND_ORIGIN}" if lang == "mr" 
            else f"अर्थसेतु ऐप यहाँ उपयोग करें:\n{FRONTEND_ORIGIN}" if lang == "hi"
            else f"You can access the ArthSetu App here:\n{FRONTEND_ORIGIN}"
        )
        state["final_response"] = msg
    elif agent_outputs:
        answer = _synthesize_with_llm(state)
        state["local_reply"] = answer is None
        state["final_response"] = answer or build_reply(state)
    return state


def _detect_language(text: str, preferred: str | None = None) -> str:
    """Return the language code of the text. ``preferred`` is the language chosen in the profile."""
    code = detect_language(text, preferred)
    return code if code in LANGUAGE_MAP else DEFAULT_LANGUAGE


def _classify_with_llm(raw: str, detected_lang: str, profile: dict[str, Any]) -> dict[str, str] | None:
    """Use the LLM for intent classification tailored with user persona context."""
    user_persona = format_user_persona(profile)

    system_prompt = f"""You are Sutradhar, the orchestrator of ArthSetu, India's AI financial guardian.
Detect language, classify intent from {INTENT_LABELS}, and detect emotional register from {EMOTION_LABELS}.

{user_persona}

Analyze the message under the user's financial profile.
CRITICAL: If the user explicitly asks to speak in a specific language (e.g. 'speak in Marathi', 'मराठीत बोला'), you MUST change the 'language' field to that language's ISO code (e.g. 'mr', 'hi', 'en', 'bn', 'gu', 'ta', 'te', 'pa', 'ur'). Do not just echo the language they typed in if they are requesting a switch.
Return only valid JSON.
"""

    prompt = (
        "Return JSON with keys: language, intent, emotional_register.\n"
        f"Detected language hint: {detected_lang}\n"
        f"User message: {raw}"
    )

    try:
        response_text = call_llm(
            prompt=prompt,
            system_prompt=system_prompt,
            response_format="json",
            model=SUTRADHAR_MODEL
        )
        if not response_text:
            return None

        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            lines = cleaned_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned_text = "\n".join(lines).strip()

        parsed = json.loads(cleaned_text)
        intent = parsed.get("intent", "general")
        emotion = parsed.get("emotional_register", "calm")
        return {
            "language": parsed.get("language") if parsed.get("language") in LANGUAGE_MAP else detected_lang,
            "intent": intent if intent in INTENT_LABELS else "general",
            "emotional_register": emotion if emotion in EMOTION_LABELS else "calm",
        }
    except Exception:
        return None


def _classify_locally(raw: str, detected_lang: str) -> dict[str, str]:
    """Classify intent with deterministic keyword rules."""
    words = normalise(raw)
    intent = next((label for label, keywords in INTENT_KEYWORDS if has_any(words, keywords)), "general")
    if intent in ("general", "pwa_link"):
        if is_about_a_loan(raw):
            intent = "plan"
        elif read_monthly_amounts(raw):
            intent = "budget"
    text = raw.lower()
    emotion = "urgent" if any(word in text for word in ["urgent", "immediately", "now", "abhi", "तुरंत"]) else "calm"
    if any(word in text for word in ["worried", "scared", "problem", "help", "डर", "परेशान"]):
        emotion = "stressed"
    if any(word in text for word in ["?", "how", "kaise", "what", "क्या"]):
        emotion = "curious" if emotion == "calm" else emotion
    return {"language": detected_lang, "intent": intent, "emotional_register": emotion}


def _synthesize_with_llm(state: dict[str, Any]) -> str | None:
    """Use the LLM for final response synthesis incorporating user persona and conversation history."""
    profile = state.get("user_profile", {})
    user_persona = format_user_persona(profile)

    # Multi-turn conversation memory — inject recent context
    from core.memory import get_recent_context
    conversation_history = get_recent_context(state.get("user_id", "citizen_default"), limit=5)
    history_block = ""
    if conversation_history:
        history_block = f"\n\nRecent Conversation History (for context continuity):\n{conversation_history}\n\nUse this history to understand follow-up questions, references to previous answers, or continued topics. Do NOT repeat previous answers."

    system_prompt = f"""You are Sutradhar, the orchestrator of ArthSetu, India's AI financial guardian.
Your PRIMARY GOAL is to directly answer the user's question or address their input. Never recommend specific financial products by brand.

{user_persona}{history_block}

For final answers:
- **Directly answer the user's question first.** If they ask about KYC, explain KYC. If they ask about a scheme, explain the scheme. Do NOT ignore their question.
- If the user says "tell me more", "explain", "what about the second point", etc., use the conversation history above to understand what they're referring to.
- ONLY mention fraud/scam if a scam is actually detected or the user asked about it. Otherwise, stay completely silent about fraud/security.
- ONLY provide deep financial analysis or Arth Score details if the user explicitly asked about their finances, budget, or score.
- Do NOT pad your answer with unsolicited advice about their budget or emergency fund unless they asked for it.
- Give 2-4 concrete next steps only if appropriate for the query.
- State the Arth Score exactly out of 100 as provided (e.g., 70/100) ONLY if relevant to the query.
- Keep it WhatsApp-friendly: short paragraphs, no jargon, no long tables.
- Synthesize based on the user's specific context (e.g. adjust tone/actions if they are a low-income farmer or have high debt).
- For any Indian regional language (like mr, hi, bn, gu, pa, ta, te, ur, kn, ml), you MUST output the response in its native authentic script (e.g., Devanagari, Bengali, Tamil, etc.).
- Do NOT use the Latin/English alphabet to write out regional languages (no transliteration/Hinglish).
- If language is en (English), answer in English.
Return only valid JSON with key 'synthesis' only.
"""

    prompt = (
        f"Language: {state.get('language', 'hi')}\n"
        f"Emotion: {state.get('emotional_register', 'calm')}\n"
        f"User message: {state.get('raw_input', '')}\n"
        f"Agent outputs: {json.dumps(state.get('agent_outputs', {}), ensure_ascii=False)}\n"
        "Return JSON with key synthesis only. Make the synthesis friendly and practical. Use the requested language exactly. Do NOT mention agent findings if they are irrelevant to the user message."
    )


    try:
        response_text = call_llm(
            prompt=prompt,
            system_prompt=system_prompt,
            response_format="json",
            model=SUTRADHAR_MODEL
        )
        if not response_text:
            return None

        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            lines = cleaned_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned_text = "\n".join(lines).strip()

        parsed = json.loads(cleaned_text)
        return str(parsed.get("synthesis", "")).strip() or None
    except Exception:
        return None


