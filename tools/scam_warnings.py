"""Tell safety advice ("never share your OTP") apart from a request to share it.

Scammers copy bank wording, so advice is ignored only when it has no condition or exception:
"do not share this OTP with anyone except our officer" still counts as a request.
"""

from __future__ import annotations

import re
import unicodedata

from core.replies import has_any
from tools.scam_words import SECRET, SHARE

_VERB = r"(?:share|send|give|tell|disclose|reveal|forward|enter|provide)"
_VERBS = rf"{_VERB}(?:\s*(?:,|/|or|and)\s*{_VERB})*"
_ADVICE = re.compile(unicodedata.normalize("NFC", "|".join([
    # English and Hindi in Latin letters
    rf"\b(?:do not|don't|don’t|dont|never|avoid|should not|shouldn't|must not)\s+(?:ever\s+)?{_VERBS}\b",
    rf"\b(?:never|not|doesn't|won't)\s+(?:ever\s+)?(?:ask|asks|request|requests|call|calls)\b(?:\s+(?:you|customers|anyone))?(?:\s+(?:for|to))?(?:\s+{_VERBS}\b)?",
    r"\b(?:share\s+)?(?:na|mat)\s+(?:kare|karen|karein|karo|karna|kariye|batana|batao|bataye|batayen|bataen|bataiye|dena|den|dein|bhejna|bhejo|bhejen)\b",
    # Hindi and Marathi
    r"(?:शेयर|शेअर|साझा)\s+(?:न|ना|मत)\s+(?:करें|करो|करना|करिए|कीजिए)",
    r"(?<!\S)(?:न|ना|मत)\s+(?:बताएं|बताएँ|बतायें|बताओ|बताना|बताइए|बताइये|दें|देना|दीजिए|भेजें|भेजो|भेजना|(?:शेयर|साझा)\s+(?:करें|करो))(?!\S*[ा-ौ])",
    r"(?:(?:शेअर|शेयर)\s+करू|सांगू|देऊ|पाठवू)\s+नका",
    # Bengali, Gujarati, Punjabi
    r"(?:শেয়ার\s+করবেন|বলবেন|দেবেন|জানাবেন|পাঠাবেন)\s+না",
    r"શેર\s+(?:ન|ના)\s+કરો|શેર\s+કરશો\s+(?:નહીં|નહિ)|(?<!\S)(?:ન|ના)\s+(?:આપો|કહો|જણાવો|મોકલો)|(?:આપશો|કહેશો|જણાવશો|મોકલશો)\s+(?:નહીં|નહિ)",
    r"(?:ਸਾਂਝਾ|ਸਾਂਝੀ|ਸ਼ੇਅਰ)\s+ਨਾ\s+ਕਰੋ|(?<!\S)ਨਾ\s+(?:ਦੱਸੋ|ਦਿਓ|ਭੇਜੋ)",
    # Tamil, Telugu, Urdu
    r"(?:பகிர|சொல்ல|கொடுக்க|அனுப்ப|தெரிவிக்க)\s+வேண்டாம்|(?:பகிரா|சொல்லா|கொடுக்கா|அனுப்பா|தெரிவிக்கா)தீர்கள்",
    r"(?:షేర్\s+చేయ|చెప్ప|ఇవ్వ|పంప|పంచుకో|తెలియజేయ)\s*(?:వద్దు|కండి|కూడదు)",
    r"شیئر\s+(?:نہ|مت)\s+(?:کریں|کرو|کرنا)|(?<!\S)(?:نہ|مت)\s+(?:بتائیں|بتاؤ|بتانا|دیں|بھیجیں)",
])))
# Words that turn advice into a condition or an exception
_EXCEPTION = re.compile(unicodedata.normalize("NFC", "|".join([
    r"\b(?:if|unless|until|except|but|other than|apart from|besides|only|why|without|otherwise|who is not|who isn't|who are not|outside|agar|sirf|siwaye)\b",
    r"(?<!\S)(?:अगर|यदि|वरना|सिर्फ|सिर्फ़|केवल|जर|फक्त|যদি|শুধু|જો|માત્ર|ફક્ત|ਜੇ|ਸਿਰਫ|ਸਿਰਫ਼|اگر|صرف|ورنہ)(?!\S)",
    "सिवाय|के अलावा|छोड़कर|शिवाय|सोडून|ছাড়া|বাদে|સિવાય|ਸਿਵਾਏ|ਤੋਂ ਇਲਾਵਾ|தவிர|மட்டும்|తప్ప|మాత్రమే|سوائے|کے علاوہ",
])))
# "Do not share it. If you did not request it, call us" is normal, so a next sentence starting with "if" is no exception.
_STARTS_WITH_EXCEPTION = re.compile(rf"\W*(?!(?:if|agar|अगर|यदि|जर|যদি|જો|ਜੇ|اگر)(?!\S))(?:{_EXCEPTION.pattern})")
_CLAUSE_END = re.compile(r"([.!?;](?=\s|$)|।|۔|,(?!\d)|،)")
_SHARE_LEFT = [*SHARE, "share", "send", "give", "enter", "tell", "forward", "reply", "शेयर", "बताओ", "भेज", "साझा", "पाठवा"]


def remove_advice(text: str) -> str:
    """Return normalised text without safety advice, so that only real requests are scored."""
    text = re.sub(rf"\b({_VERB})\s*,\s*(?={_VERB}\b)", r"\1 or ", text)
    parts = _CLAUSE_END.split(text)
    advice = []
    for index in range(0, len(parts), 2):
        following = parts[index + 2] if index + 2 < len(parts) else ""
        if not _ADVICE.search(parts[index]) or _EXCEPTION.search(parts[index]) or _STARTS_WITH_EXCEPTION.match(following):
            continue
        parts[index] = _ADVICE.sub(" ", parts[index])
        advice.append(index)

    # With no request left anywhere, the OTP or PIN named in the advice means nothing either.
    if advice and not has_any("".join(parts), _SHARE_LEFT):
        for index in advice:
            for word in sorted(SECRET, key=len, reverse=True):
                parts[index] = parts[index].replace(word, " ")
    return "".join(parts)
