"""Replies, language detection and amount parsing that work without an LLM.

Used whenever Amazon Bedrock is unset or does not answer. Scheme benefits and score tips
exist in English, Hindi and Marathi only; other languages get the scheme names and links.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

REPLY_LANGUAGES = ("en", "hi", "mr", "bn", "gu", "pa", "ta", "te", "ur")

_SCRIPTS = [
    ("bn", "ঀ-৿"), ("pa", "਀-੿"), ("gu", "઀-૿"), ("or", "଀-୿"),
    ("ta", "஀-௿"), ("te", "ఀ-౿"), ("kn", "ಀ-೿"), ("ml", "ഀ-ൿ"),
    ("ur", "؀-ۿ"), ("hi", "ऀ-ॿ"),
]
_MARATHI_WORDS = {
    "आहे", "आहेत", "नाही", "मला", "माझे", "माझा", "माझी", "माझ्या", "तुमचे", "तुमचा", "तुमची", "तुमच्या", "आपले", "आपल्या",
    "काय", "कसे", "कशी", "कसा", "पाहिजे", "हवी", "हवे", "झाले", "होईल", "केली", "केले", "जाईल", "पाठवा", "सांगा", "आणि",
    "खाते", "बँक", "बँकेचे", "पैसे", "किती", "कोणती", "कोणत्या", "मिळेल", "वीज", "साठी", "हा", "हे", "ही",
}
_HINDI_WORDS = {"है", "हैं", "क्या", "मैं", "मुझे", "मेरा", "मेरी", "मेरे", "नहीं", "और", "का", "की", "के", "में", "से", "को", "कैसे"}
_HINGLISH_WORDS = {
    "kya", "hai", "hain", "mera", "meri", "mere", "mujhe", "kaise", "nahi", "nahin", "aapka", "aapko", "karo", "karna",
    "chahiye", "paisa", "paise", "kitna", "batao", "bataye", "yeh", "kharcha", "bachat",
}


def normalise(text: str) -> str:
    """Lower-case, use one Unicode form for each letter, and join lines."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text.lower().replace("‌", "").replace("‍", "")))


def has_any(text: str, words: list[str]) -> bool:
    """Return True if ``text`` (normalised) contains any word. Latin words must be whole words."""
    for word in words:
        word = normalise(word)
        if word.isascii():
            if re.search(rf"(?<![a-z0-9]){re.escape(word)}(?:s|es)?(?![a-z0-9])", text):
                return True
        elif word in text:
            return True
    return False


def detect_language(text: str, preferred: str | None = None) -> str | None:
    """Detect the language from its script. ``preferred`` settles Hindi or Marathi when the words don't."""
    counts = {code: len(re.findall(f"[{span}]", text)) for code, span in _SCRIPTS}
    code = max(counts, key=lambda item: counts[item])
    words = set(re.findall(r"[^\s.,!?।;:()\"'\-]+", text.lower()))
    if not counts[code]:
        if not re.search(r"[A-Za-z]", text):
            return None
        return "hi" if len(words & _HINGLISH_WORDS) >= 2 else "en"
    if code == "hi":
        marathi, hindi = len(words & _MARATHI_WORDS), len(words & _HINDI_WORDS)
        if marathi != hindi:
            return "mr" if marathi > hindi else "hi"
        return "mr" if preferred == "mr" else "hi"
    return code


# Amounts

_INCOME_WORDS = [
    "income", "salary", "earn", "earning", "kamai", "kamata", "आय", "कमाई", "वेतन", "पगार", "उत्पन्न", "तनख्वाह", "আয়", "বেতন",
    "આવક", "પગાર", "ਆਮਦਨ", "ਕਮਾਈ", "ਤਨਖਾਹ", "வருமான", "சம்பள", "ఆదాయ", "జీతం", "آمدنی", "تنخواہ",
]
_EXPENSE_WORDS = [
    "expense", "spend", "spending", "kharch", "kharcha", "खर्च", "खर्चा", "খরচ", "ખર્ચ", "ਖਰਚ", "ਖ਼ਰਚ", "செலவ", "ఖర్చు", "خرچ",
]
_EMI_WORDS = ["emi", "ईएमआई", "किस्त", "हप्ता", "ইএমআই", "কিস্তি", "ઈએમઆઈ", "હપ્તો", "ਕਿਸ਼ਤ", "தவணை", "ఈఎంఐ", "వాయిదా", "قسط"]
_NOT_MONTHLY = ["daily", "per day", "a day", "weekly", "per week", "yearly", "per year", "annual", "a year", "रोज", "सालाना", "वार्षिक"]
_AMOUNT = re.compile(r"(\d+(?:,\d+)*(?:\.\d+)?)\s*(k\b|thousand|hazaar|hazar|हजार|हज़ार|lakh|lac|लाख)?(?!\s*(?:%|percent|month|महीन|महिन))")


def read_monthly_amounts(text: str) -> dict[str, float]:
    """Read monthly income, expenses and EMI that the user states with a number."""
    text = normalise(text)
    if has_any(text, _NOT_MONTHLY):
        return {}
    places = [
        (match.start(), match.end(), field)
        for field, words in (
            ("monthly_income_inr", _INCOME_WORDS), ("monthly_expenses_inr", _EXPENSE_WORDS), ("monthly_debt_emi_inr", _EMI_WORDS),
        )
        for word in words
        for match in re.finditer((rf"\b{word}s?\b" if word.isascii() else re.escape(normalise(word))), text)
    ]
    found: dict[str, float] = {}
    for match in _AMOUNT.finditer(text):
        value = float(match.group(1).replace(",", ""))
        unit = match.group(2) or ""
        value *= 100000 if unit in {"lakh", "lac", "लाख"} else 1000 if unit else 1
        near = []
        for start, end, field in places:
            between = text[end:match.start()] if end <= match.start() else text[match.end():start]
            near.append((len(between) + (20 if re.search(r"[,;،।]", between) else 0), field))
        if value >= 100 and near and min(near)[0] <= 25:
            found.setdefault(min(near)[1], value)
    return found


# Phrases

_REASONS = {
    "secret": {"otp_request", "merchant_refund_pin", "upi_collect_fraud", "aadhaar_pan_update"},
    "threat": {
        "kyc_expiry", "urgent_payment", "bank_account_block", "electricity_disconnect", "sim_block", "fake_police",
        "loan_app_harassment", "fake_courier", "urgent_action_phishing", "unauthorized_login_scam",
    },
    "money": {
        "instant_loan_fee", "lottery_prize", "fake_job_fee", "investment_doubling", "insurance_refund", "qr_receive_money",
        "crypto_forex", "charity_pressure", "emi_moratorium_fee", "lucky_draw_aggressive",
    },
    "link": {
        "remote_access", "cashback_link", "suspicious_shortlink", "subsidy_phishing", "tax_refund_phishing", "card_limit_increase",
    },
}

PHRASES: dict[str, dict[str, str]] = {
    "en": {
        "scam": "⚠️ This looks like a scam.",
        "caution": "⚠️ Be careful. This message has warning signs.",
        "secret": "It asks for an OTP, PIN or identity details.",
        "threat": "It uses fear or hurry to make you act.",
        "money": "It offers money or work, or asks for a fee first.",
        "link": "It wants you to open a link or install an app.",
        "steps": "What to do:\n1. Do not reply, pay, or open any link.\n2. Never share an OTP, PIN or CVV with anyone.\n3. If you have already paid, call 1930 now and tell your bank. You can also report it at cybercrime.gov.in.",
        "no_signs": "I found no known scam signs, but that does not prove it is safe. Never share an OTP or PIN, and never pay a fee to receive money. To be sure, call your bank on the number printed on your card.",
        "apr_high": "This loan is very expensive: about {apr}% a year. Compare it with a bank or an RBI-registered lender before you agree.",
        "apr": "This loan costs about {apr}% a year. Compare it with other lenders before you agree.",
        "loan_ask": "I can work out the real yearly cost of a loan. Write it like this: \"Loan ₹10,000, repay ₹12,000, 6 months\".",
        "scheme_one": "About this scheme:",
        "schemes": "Schemes you could check:",
        "scheme_check": "Confirm on the official website that you qualify. Do not pay an agent.",
        "scheme_none": "I found no matching scheme yet. Add your work, age and income to your profile and ask again.",
        "budget": "Each month: income ₹{income}, expenses ₹{expenses}, EMI ₹{emi}. That leaves ₹{left}. Put ₹{save} aside for emergencies as soon as your income arrives.",
        "budget_short": "Each month you spend ₹{short} more than you earn (income ₹{income}, expenses and EMI ₹{out}). Avoid new loans, and cut the largest expense that is not essential first.",
        "budget_ask": "Tell me your monthly income and expenses. For example: \"Income 20000, expenses 15000\".",
        "score": "Your Arth Score is {score}/100.",
        "document": "Before you sign, check these:\n1. The total amount you will pay, not only the monthly amount.\n2. All fees and penalties.\n3. The rules for cancelling or closing early.\nAsk for every charge in writing.",
        "general": "I cannot give a full answer to this right now. I can help with these:\n1. Check whether a message is a scam\n2. Find government schemes\n3. Make a monthly budget\n4. Work out the real cost of a loan",
    },
    "hi": {
        "scam": "⚠️ यह धोखाधड़ी लगती है।",
        "caution": "⚠️ सावधान रहें। इस संदेश में खतरे के संकेत हैं।",
        "secret": "इसमें OTP, PIN या पहचान की जानकारी माँगी गई है।",
        "threat": "यह डर या जल्दबाज़ी दिखाकर आपसे काम करवाना चाहता है।",
        "money": "इसमें पैसे या काम का लालच है, या पहले फीस माँगी गई है।",
        "link": "यह आपसे लिंक खुलवाना या ऐप डलवाना चाहता है।",
        "steps": "क्या करें:\n1. जवाब न दें, पैसे न भेजें और कोई लिंक न खोलें।\n2. OTP, PIN या CVV किसी को न बताएं।\n3. अगर पैसे भेज चुके हैं तो तुरंत 1930 पर कॉल करें और अपने बैंक को बताएं। cybercrime.gov.in पर भी शिकायत कर सकते हैं।",
        "no_signs": "मुझे धोखाधड़ी का कोई जाना-पहचाना संकेत नहीं मिला, लेकिन इससे यह पक्का नहीं होता कि संदेश सुरक्षित है। OTP या PIN कभी न बताएं, और पैसे पाने के लिए कभी फीस न दें। पक्का करने के लिए अपने कार्ड पर छपे नंबर पर बैंक को कॉल करें।",
        "apr_high": "यह लोन बहुत महंगा है: साल का लगभग {apr}% ब्याज। हाँ कहने से पहले बैंक या RBI में पंजीकृत कंपनी से तुलना करें।",
        "apr": "इस लोन पर साल का लगभग {apr}% खर्च आता है। हाँ कहने से पहले दूसरी जगह से तुलना करें।",
        "loan_ask": "मैं लोन का असली सालाना खर्च निकाल सकता हूँ। ऐसे लिखें: \"लोन ₹10,000, वापसी ₹12,000, 6 महीने\"।",
        "scheme_one": "इस योजना के बारे में:",
        "schemes": "ये योजनाएं देख सकते हैं:",
        "scheme_check": "सरकारी वेबसाइट पर देख लें कि आप पात्र हैं या नहीं। किसी एजेंट को पैसे न दें।",
        "scheme_none": "अभी कोई मेल खाती योजना नहीं मिली। प्रोफ़ाइल में अपना काम, उम्र और आय भरें और फिर पूछें।",
        "budget": "हर महीने: आय ₹{income}, खर्च ₹{expenses}, EMI ₹{emi}। बचते हैं ₹{left}। आय आते ही ₹{save} आपात समय के लिए अलग रखें।",
        "budget_short": "आप हर महीने कमाई से ₹{short} ज़्यादा खर्च कर रहे हैं (आय ₹{income}, खर्च और EMI ₹{out})। नया लोन न लें, और पहले सबसे बड़ा गैर-ज़रूरी खर्च घटाएं।",
        "budget_ask": "अपनी महीने की आय और खर्च बताएं। जैसे: \"आय 20000, खर्च 15000\"।",
        "score": "आपका Arth Score {score}/100 है।",
        "document": "साइन करने से पहले ये देखें:\n1. कुल कितना पैसा देना होगा, सिर्फ़ महीने की रकम नहीं।\n2. सारी फीस और जुर्माना।\n3. बीच में बंद या रद्द करने के नियम।\nहर चार्ज लिखित में माँगें।",
        "general": "मैं अभी इसका पूरा जवाब नहीं दे सकता। मैं इनमें मदद कर सकता हूँ:\n1. कोई संदेश धोखाधड़ी है या नहीं, यह जाँचना\n2. सरकारी योजनाएं ढूंढना\n3. महीने का बजट बनाना\n4. लोन का असली खर्च निकालना",
    },
    "mr": {
        "scam": "⚠️ ही फसवणूक वाटते.",
        "caution": "⚠️ सावध राहा. या संदेशात धोक्याची चिन्हे आहेत.",
        "secret": "यात OTP, PIN किंवा ओळखीची माहिती मागितली आहे.",
        "threat": "भीती किंवा घाई दाखवून तुमच्याकडून काम करून घेण्याचा प्रयत्न आहे.",
        "money": "यात पैसे किंवा कामाचे आमिष आहे, किंवा आधी फी मागितली आहे.",
        "link": "तुम्ही लिंक उघडावी किंवा ॲप घ्यावे, असा प्रयत्न आहे.",
        "steps": "काय करावे:\n1. उत्तर देऊ नका, पैसे पाठवू नका आणि लिंक उघडू नका.\n2. OTP, PIN किंवा CVV कोणालाही सांगू नका.\n3. पैसे गेले असतील तर लगेच 1930 वर कॉल करा आणि बँकेला कळवा. cybercrime.gov.in वरही तक्रार करता येते.",
        "no_signs": "मला फसवणुकीचे ओळखीचे चिन्ह सापडले नाही, पण त्यामुळे संदेश सुरक्षित आहे असे सिद्ध होत नाही. OTP किंवा PIN कधीही सांगू नका, आणि पैसे मिळवण्यासाठी कधीही फी देऊ नका. खात्रीसाठी कार्डवर छापलेल्या नंबरवर बँकेला कॉल करा.",
        "apr_high": "हे कर्ज खूप महाग आहे: वर्षाला सुमारे {apr}%. होकार देण्याआधी बँक किंवा RBI नोंदणीकृत कंपनीशी तुलना करा.",
        "apr": "या कर्जाचा खर्च वर्षाला सुमारे {apr}% आहे. होकार देण्याआधी इतर ठिकाणी तुलना करा.",
        "loan_ask": "मी कर्जाचा खरा वार्षिक खर्च काढू शकतो. असे लिहा: \"कर्ज ₹10,000, परतफेड ₹12,000, 6 महिने\".",
        "scheme_one": "या योजनेबद्दल:",
        "schemes": "या योजना पाहू शकता:",
        "scheme_check": "तुम्ही पात्र आहात का ते सरकारी वेबसाइटवर तपासा. एजंटला पैसे देऊ नका.",
        "scheme_none": "अजून जुळणारी योजना सापडली नाही. प्रोफाइलमध्ये तुमचे काम, वय आणि उत्पन्न भरा आणि पुन्हा विचारा.",
        "budget": "दर महिन्याला: उत्पन्न ₹{income}, खर्च ₹{expenses}, EMI ₹{emi}. उरतात ₹{left}. उत्पन्न येताच ₹{save} अडचणीच्या वेळेसाठी बाजूला ठेवा.",
        "budget_short": "तुम्ही दर महिन्याला कमाईपेक्षा ₹{short} जास्त खर्च करत आहात (उत्पन्न ₹{income}, खर्च आणि EMI ₹{out}). नवीन कर्ज घेऊ नका, आणि आधी सर्वात मोठा अनावश्यक खर्च कमी करा.",
        "budget_ask": "तुमचे महिन्याचे उत्पन्न आणि खर्च सांगा. उदा.: \"उत्पन्न 20000, खर्च 15000\".",
        "score": "तुमचा Arth Score {score}/100 आहे.",
        "document": "सही करण्याआधी हे तपासा:\n1. एकूण किती पैसे द्यावे लागतील, फक्त महिन्याची रक्कम नाही.\n2. सर्व फी आणि दंड.\n3. मध्येच बंद किंवा रद्द करण्याचे नियम.\nप्रत्येक शुल्क लेखी मागा.",
        "general": "मी आत्ता याचे पूर्ण उत्तर देऊ शकत नाही. मी यात मदत करू शकतो:\n1. संदेश फसवणूक आहे का ते तपासणे\n2. सरकारी योजना शोधणे\n3. महिन्याचे बजेट बनवणे\n4. कर्जाचा खरा खर्च काढणे",
    },
    "bn": {
        "scam": "⚠️ এটি প্রতারণা বলে মনে হচ্ছে।",
        "caution": "⚠️ সাবধান থাকুন। এই মেসেজে বিপদের লক্ষণ আছে।",
        "secret": "এতে OTP, PIN বা পরিচয়ের তথ্য চাওয়া হয়েছে।",
        "threat": "এটি ভয় বা তাড়া দেখিয়ে আপনাকে দিয়ে কাজ করাতে চায়।",
        "money": "এতে টাকা বা কাজের লোভ দেখানো হয়েছে, অথবা আগে ফি চাওয়া হয়েছে।",
        "link": "এটি আপনাকে দিয়ে লিঙ্ক খোলাতে বা অ্যাপ ইনস্টল করাতে চায়।",
        "steps": "কী করবেন:\n1. উত্তর দেবেন না, টাকা পাঠাবেন না, কোনো লিঙ্ক খুলবেন না।\n2. OTP, PIN বা CVV কাউকে বলবেন না।\n3. টাকা চলে গেলে এখনই 1930 নম্বরে কল করুন এবং ব্যাঙ্ককে জানান। cybercrime.gov.in-এও অভিযোগ করতে পারেন।",
        "no_signs": "প্রতারণার কোনো চেনা লক্ষণ পাইনি, কিন্তু তাতে এটি নিরাপদ প্রমাণ হয় না। OTP বা PIN কখনও বলবেন না, আর টাকা পাওয়ার জন্য কখনও ফি দেবেন না। নিশ্চিত হতে কার্ডে ছাপা নম্বরে ব্যাঙ্কে কল করুন।",
        "apr_high": "এই ঋণ খুব দামি: বছরে প্রায় {apr}%। রাজি হওয়ার আগে ব্যাঙ্ক বা RBI-নিবন্ধিত সংস্থার সঙ্গে তুলনা করুন।",
        "apr": "এই ঋণের খরচ বছরে প্রায় {apr}%। রাজি হওয়ার আগে অন্য জায়গার সঙ্গে তুলনা করুন।",
        "loan_ask": "আমি ঋণের আসল বার্ষিক খরচ হিসাব করতে পারি। এভাবে লিখুন: \"ঋণ ₹10,000, ফেরত ₹12,000, 6 মাস\"।",
        "scheme_one": "এই প্রকল্প সম্পর্কে:",
        "schemes": "এই প্রকল্পগুলি দেখতে পারেন:",
        "scheme_check": "আপনি যোগ্য কি না তা সরকারি ওয়েবসাইটে দেখে নিন। কোনো এজেন্টকে টাকা দেবেন না।",
        "scheme_none": "এখনও মানানসই প্রকল্প পাইনি। প্রোফাইলে আপনার কাজ, বয়স ও আয় লিখে আবার জিজ্ঞাসা করুন।",
        "budget": "প্রতি মাসে: আয় ₹{income}, খরচ ₹{expenses}, EMI ₹{emi}। হাতে থাকে ₹{left}। আয় এলেই ₹{save} জরুরি সময়ের জন্য আলাদা রাখুন।",
        "budget_short": "আপনি প্রতি মাসে আয়ের চেয়ে ₹{short} বেশি খরচ করছেন (আয় ₹{income}, খরচ ও EMI ₹{out})। নতুন ঋণ নেবেন না, আর আগে সবচেয়ে বড় অপ্রয়োজনীয় খরচ কমান।",
        "budget_ask": "আপনার মাসিক আয় ও খরচ বলুন। যেমন: \"আয় 20000, খরচ 15000\"।",
        "score": "আপনার Arth Score {score}/100।",
        "document": "সই করার আগে এগুলি দেখুন:\n1. মোট কত টাকা দিতে হবে, শুধু মাসের টাকা নয়।\n2. সব ফি ও জরিমানা।\n3. মাঝপথে বন্ধ বা বাতিল করার নিয়ম।\nপ্রতিটি চার্জ লিখিতভাবে চান।",
        "general": "আমি এখন এর পুরো উত্তর দিতে পারছি না। আমি এগুলিতে সাহায্য করতে পারি:\n1. মেসেজটি প্রতারণা কি না তা যাচাই\n2. সরকারি প্রকল্প খোঁজা\n3. মাসিক বাজেট তৈরি\n4. ঋণের আসল খরচ হিসাব",
    },
    "gu": {
        "scam": "⚠️ આ છેતરપિંડી લાગે છે.",
        "caution": "⚠️ સાવધાન રહો. આ સંદેશમાં જોખમના સંકેત છે.",
        "secret": "તેમાં OTP, PIN અથવા ઓળખની માહિતી માંગી છે.",
        "threat": "તે ડર અથવા ઉતાવળ બતાવીને તમારી પાસે કામ કરાવવા માંગે છે.",
        "money": "તેમાં પૈસા કે કામની લાલચ છે, અથવા પહેલાં ફી માંગી છે.",
        "link": "તે તમારી પાસે લિંક ખોલાવવા કે એપ ઇન્સ્ટોલ કરાવવા માંગે છે.",
        "steps": "શું કરવું:\n1. જવાબ ન આપો, પૈસા ન મોકલો અને કોઈ લિંક ન ખોલો.\n2. OTP, PIN કે CVV કોઈને ન કહો.\n3. પૈસા જતા રહ્યા હોય તો તરત 1930 પર કૉલ કરો અને બેંકને જણાવો. cybercrime.gov.in પર પણ ફરિયાદ કરી શકો છો.",
        "no_signs": "મને છેતરપિંડીનો કોઈ જાણીતો સંકેત મળ્યો નથી, પણ તેથી સંદેશ સુરક્ષિત છે એવું સાબિત થતું નથી. OTP કે PIN ક્યારેય ન કહો, અને પૈસા મેળવવા માટે ક્યારેય ફી ન ભરો. ખાતરી કરવા કાર્ડ પર છાપેલા નંબર પર બેંકને કૉલ કરો.",
        "apr_high": "આ લોન ખૂબ મોંઘી છે: વર્ષે લગભગ {apr}%. હા પાડતા પહેલાં બેંક અથવા RBI માં નોંધાયેલી કંપની સાથે સરખાવો.",
        "apr": "આ લોનનો ખર્ચ વર્ષે લગભગ {apr}% છે. હા પાડતા પહેલાં બીજી જગ્યાઓ સાથે સરખાવો.",
        "loan_ask": "હું લોનનો સાચો વાર્ષિક ખર્ચ ગણી શકું છું. આ રીતે લખો: \"લોન ₹10,000, પરત ₹12,000, 6 મહિના\".",
        "scheme_one": "આ યોજના વિશે:",
        "schemes": "આ યોજનાઓ જોઈ શકો છો:",
        "scheme_check": "તમે પાત્ર છો કે નહીં તે સરકારી વેબસાઇટ પર તપાસો. એજન્ટને પૈસા ન આપો.",
        "scheme_none": "હજી કોઈ બંધબેસતી યોજના મળી નથી. પ્રોફાઇલમાં તમારું કામ, ઉંમર અને આવક ભરો અને ફરી પૂછો.",
        "budget": "દર મહિને: આવક ₹{income}, ખર્ચ ₹{expenses}, EMI ₹{emi}. બચે છે ₹{left}. આવક આવે કે તરત ₹{save} મુશ્કેલ સમય માટે અલગ રાખો.",
        "budget_short": "તમે દર મહિને કમાણી કરતાં ₹{short} વધુ ખર્ચ કરો છો (આવક ₹{income}, ખર્ચ અને EMI ₹{out}). નવી લોન ન લો, અને પહેલાં સૌથી મોટો બિનજરૂરી ખર્ચ ઘટાડો.",
        "budget_ask": "તમારી મહિનાની આવક અને ખર્ચ જણાવો. જેમ કે: \"આવક 20000, ખર્ચ 15000\".",
        "score": "તમારો Arth Score {score}/100 છે.",
        "document": "સહી કરતા પહેલાં આ તપાસો:\n1. કુલ કેટલા પૈસા ભરવાના છે, માત્ર મહિનાની રકમ નહીં.\n2. બધી ફી અને દંડ.\n3. વચ્ચે બંધ કે રદ કરવાના નિયમો.\nદરેક ચાર્જ લેખિતમાં માંગો.",
        "general": "હું અત્યારે આનો પૂરો જવાબ આપી શકતો નથી. હું આમાં મદદ કરી શકું છું:\n1. સંદેશ છેતરપિંડી છે કે નહીં તે તપાસવું\n2. સરકારી યોજનાઓ શોધવી\n3. મહિનાનું બજેટ બનાવવું\n4. લોનનો સાચો ખર્ચ ગણવો",
    },
    "pa": {
        "scam": "⚠️ ਇਹ ਧੋਖਾਧੜੀ ਲੱਗਦੀ ਹੈ।",
        "caution": "⚠️ ਸਾਵਧਾਨ ਰਹੋ। ਇਸ ਸੁਨੇਹੇ ਵਿੱਚ ਖ਼ਤਰੇ ਦੇ ਸੰਕੇਤ ਹਨ।",
        "secret": "ਇਸ ਵਿੱਚ OTP, PIN ਜਾਂ ਪਛਾਣ ਦੀ ਜਾਣਕਾਰੀ ਮੰਗੀ ਗਈ ਹੈ।",
        "threat": "ਇਹ ਡਰ ਜਾਂ ਕਾਹਲੀ ਦਿਖਾ ਕੇ ਤੁਹਾਡੇ ਤੋਂ ਕੰਮ ਕਰਵਾਉਣਾ ਚਾਹੁੰਦਾ ਹੈ।",
        "money": "ਇਸ ਵਿੱਚ ਪੈਸੇ ਜਾਂ ਕੰਮ ਦਾ ਲਾਲਚ ਹੈ, ਜਾਂ ਪਹਿਲਾਂ ਫੀਸ ਮੰਗੀ ਗਈ ਹੈ।",
        "link": "ਇਹ ਤੁਹਾਡੇ ਤੋਂ ਲਿੰਕ ਖੁਲ੍ਹਵਾਉਣਾ ਜਾਂ ਐਪ ਪਵਾਉਣਾ ਚਾਹੁੰਦਾ ਹੈ।",
        "steps": "ਕੀ ਕਰਨਾ ਹੈ:\n1. ਜਵਾਬ ਨਾ ਦਿਓ, ਪੈਸੇ ਨਾ ਭੇਜੋ ਅਤੇ ਕੋਈ ਲਿੰਕ ਨਾ ਖੋਲ੍ਹੋ।\n2. OTP, PIN ਜਾਂ CVV ਕਿਸੇ ਨੂੰ ਨਾ ਦੱਸੋ।\n3. ਜੇ ਪੈਸੇ ਚਲੇ ਗਏ ਹਨ ਤਾਂ ਤੁਰੰਤ 1930 'ਤੇ ਕਾਲ ਕਰੋ ਅਤੇ ਆਪਣੇ ਬੈਂਕ ਨੂੰ ਦੱਸੋ। cybercrime.gov.in 'ਤੇ ਵੀ ਸ਼ਿਕਾਇਤ ਕਰ ਸਕਦੇ ਹੋ।",
        "no_signs": "ਮੈਨੂੰ ਧੋਖਾਧੜੀ ਦਾ ਕੋਈ ਜਾਣਿਆ-ਪਛਾਣਿਆ ਸੰਕੇਤ ਨਹੀਂ ਮਿਲਿਆ, ਪਰ ਇਸ ਨਾਲ ਸੁਨੇਹਾ ਸੁਰੱਖਿਅਤ ਸਾਬਤ ਨਹੀਂ ਹੁੰਦਾ। OTP ਜਾਂ PIN ਕਦੇ ਨਾ ਦੱਸੋ, ਅਤੇ ਪੈਸੇ ਲੈਣ ਲਈ ਕਦੇ ਫੀਸ ਨਾ ਦਿਓ। ਪੱਕਾ ਕਰਨ ਲਈ ਕਾਰਡ 'ਤੇ ਛਪੇ ਨੰਬਰ 'ਤੇ ਬੈਂਕ ਨੂੰ ਕਾਲ ਕਰੋ।",
        "apr_high": "ਇਹ ਕਰਜ਼ਾ ਬਹੁਤ ਮਹਿੰਗਾ ਹੈ: ਸਾਲ ਦਾ ਲਗਭਗ {apr}%। ਹਾਂ ਕਹਿਣ ਤੋਂ ਪਹਿਲਾਂ ਬੈਂਕ ਜਾਂ RBI ਨਾਲ ਰਜਿਸਟਰਡ ਕੰਪਨੀ ਨਾਲ ਤੁਲਨਾ ਕਰੋ।",
        "apr": "ਇਸ ਕਰਜ਼ੇ ਦਾ ਖਰਚਾ ਸਾਲ ਦਾ ਲਗਭਗ {apr}% ਹੈ। ਹਾਂ ਕਹਿਣ ਤੋਂ ਪਹਿਲਾਂ ਹੋਰ ਥਾਵਾਂ ਨਾਲ ਤੁਲਨਾ ਕਰੋ।",
        "loan_ask": "ਮੈਂ ਕਰਜ਼ੇ ਦਾ ਅਸਲ ਸਾਲਾਨਾ ਖਰਚਾ ਕੱਢ ਸਕਦਾ ਹਾਂ। ਇਸ ਤਰ੍ਹਾਂ ਲਿਖੋ: \"ਲੋਨ ₹10,000, ਵਾਪਸੀ ₹12,000, 6 ਮਹੀਨੇ\"।",
        "scheme_one": "ਇਸ ਯੋਜਨਾ ਬਾਰੇ:",
        "schemes": "ਇਹ ਯੋਜਨਾਵਾਂ ਦੇਖ ਸਕਦੇ ਹੋ:",
        "scheme_check": "ਸਰਕਾਰੀ ਵੈੱਬਸਾਈਟ 'ਤੇ ਦੇਖੋ ਕਿ ਤੁਸੀਂ ਯੋਗ ਹੋ ਜਾਂ ਨਹੀਂ। ਕਿਸੇ ਏਜੰਟ ਨੂੰ ਪੈਸੇ ਨਾ ਦਿਓ।",
        "scheme_none": "ਅਜੇ ਕੋਈ ਮੇਲ ਖਾਂਦੀ ਯੋਜਨਾ ਨਹੀਂ ਮਿਲੀ। ਪ੍ਰੋਫਾਈਲ ਵਿੱਚ ਆਪਣਾ ਕੰਮ, ਉਮਰ ਅਤੇ ਆਮਦਨ ਭਰੋ ਅਤੇ ਫਿਰ ਪੁੱਛੋ।",
        "budget": "ਹਰ ਮਹੀਨੇ: ਆਮਦਨ ₹{income}, ਖਰਚਾ ₹{expenses}, EMI ₹{emi}। ਬਚਦੇ ਹਨ ₹{left}। ਆਮਦਨ ਆਉਂਦੇ ਹੀ ₹{save} ਔਖੇ ਸਮੇਂ ਲਈ ਵੱਖਰੇ ਰੱਖੋ।",
        "budget_short": "ਤੁਸੀਂ ਹਰ ਮਹੀਨੇ ਕਮਾਈ ਤੋਂ ₹{short} ਵੱਧ ਖਰਚ ਕਰ ਰਹੇ ਹੋ (ਆਮਦਨ ₹{income}, ਖਰਚਾ ਅਤੇ EMI ₹{out})। ਨਵਾਂ ਕਰਜ਼ਾ ਨਾ ਲਓ, ਅਤੇ ਪਹਿਲਾਂ ਸਭ ਤੋਂ ਵੱਡਾ ਬੇਲੋੜਾ ਖਰਚਾ ਘਟਾਓ।",
        "budget_ask": "ਆਪਣੀ ਮਹੀਨੇ ਦੀ ਆਮਦਨ ਅਤੇ ਖਰਚਾ ਦੱਸੋ। ਜਿਵੇਂ: \"ਆਮਦਨ 20000, ਖਰਚਾ 15000\"।",
        "score": "ਤੁਹਾਡਾ Arth Score {score}/100 ਹੈ।",
        "document": "ਦਸਤਖ਼ਤ ਕਰਨ ਤੋਂ ਪਹਿਲਾਂ ਇਹ ਦੇਖੋ:\n1. ਕੁੱਲ ਕਿੰਨੇ ਪੈਸੇ ਦੇਣੇ ਪੈਣਗੇ, ਸਿਰਫ਼ ਮਹੀਨੇ ਦੀ ਰਕਮ ਨਹੀਂ।\n2. ਸਾਰੀਆਂ ਫੀਸਾਂ ਅਤੇ ਜੁਰਮਾਨੇ।\n3. ਵਿਚਕਾਰ ਬੰਦ ਜਾਂ ਰੱਦ ਕਰਨ ਦੇ ਨਿਯਮ।\nਹਰ ਚਾਰਜ ਲਿਖਤੀ ਵਿੱਚ ਮੰਗੋ।",
        "general": "ਮੈਂ ਹੁਣ ਇਸ ਦਾ ਪੂਰਾ ਜਵਾਬ ਨਹੀਂ ਦੇ ਸਕਦਾ। ਮੈਂ ਇਨ੍ਹਾਂ ਵਿੱਚ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ:\n1. ਸੁਨੇਹਾ ਧੋਖਾਧੜੀ ਹੈ ਜਾਂ ਨਹੀਂ, ਇਹ ਜਾਂਚਣਾ\n2. ਸਰਕਾਰੀ ਯੋਜਨਾਵਾਂ ਲੱਭਣਾ\n3. ਮਹੀਨੇ ਦਾ ਬਜਟ ਬਣਾਉਣਾ\n4. ਕਰਜ਼ੇ ਦਾ ਅਸਲ ਖਰਚਾ ਕੱਢਣਾ",
    },
    "ta": {
        "scam": "⚠️ இது மோசடி போல் தெரிகிறது.",
        "caution": "⚠️ கவனமாக இருங்கள். இந்தச் செய்தியில் ஆபத்தின் அறிகுறிகள் உள்ளன.",
        "secret": "இது OTP, PIN அல்லது அடையாள விவரங்களைக் கேட்கிறது.",
        "threat": "இது பயம் அல்லது அவசரம் காட்டி உங்களைச் செயல்பட வைக்கப் பார்க்கிறது.",
        "money": "இது பணம் அல்லது வேலை ஆசை காட்டுகிறது, அல்லது முதலில் கட்டணம் கேட்கிறது.",
        "link": "இது உங்களை ஒரு லிங்கைத் திறக்க அல்லது ஆப்பை நிறுவ வைக்கப் பார்க்கிறது.",
        "steps": "என்ன செய்ய வேண்டும்:\n1. பதில் அளிக்காதீர்கள், பணம் அனுப்பாதீர்கள், எந்த லிங்கையும் திறக்காதீர்கள்.\n2. OTP, PIN அல்லது CVV-ஐ யாரிடமும் சொல்லாதீர்கள்.\n3. ஏற்கனவே பணம் அனுப்பியிருந்தால், உடனே 1930-ஐ அழைத்து, உங்கள் வங்கிக்கும் தெரிவியுங்கள். cybercrime.gov.in-லும் புகார் செய்யலாம்.",
        "no_signs": "தெரிந்த மோசடி அறிகுறி எதுவும் கிடைக்கவில்லை, ஆனால் இது பாதுகாப்பானது என்று அதனால் உறுதியாகாது. OTP அல்லது PIN-ஐ ஒருபோதும் சொல்லாதீர்கள், பணம் பெறுவதற்காக ஒருபோதும் கட்டணம் செலுத்தாதீர்கள். உறுதி செய்ய, உங்கள் கார்டில் அச்சிட்ட எண்ணில் வங்கியை அழையுங்கள்.",
        "apr_high": "இந்தக் கடன் மிகவும் விலை உயர்ந்தது: ஆண்டுக்கு சுமார் {apr}%. ஒப்புக்கொள்ளும் முன் வங்கி அல்லது RBI-யில் பதிவான நிறுவனத்துடன் ஒப்பிடுங்கள்.",
        "apr": "இந்தக் கடனின் செலவு ஆண்டுக்கு சுமார் {apr}%. ஒப்புக்கொள்ளும் முன் மற்ற இடங்களுடன் ஒப்பிடுங்கள்.",
        "loan_ask": "கடனின் உண்மையான ஆண்டுச் செலவை என்னால் கணக்கிட முடியும். இப்படி எழுதுங்கள்: \"கடன் ₹10,000, திருப்பிச் செலுத்துவது ₹12,000, 6 மாதம்\".",
        "scheme_one": "இந்தத் திட்டம் பற்றி:",
        "schemes": "இந்தத் திட்டங்களைப் பார்க்கலாம்:",
        "scheme_check": "உங்களுக்குத் தகுதி உள்ளதா என்று அரசு இணையதளத்தில் பாருங்கள். ஏஜென்டுக்குப் பணம் கொடுக்காதீர்கள்.",
        "scheme_none": "பொருந்தும் திட்டம் இன்னும் கிடைக்கவில்லை. சுயவிவரத்தில் உங்கள் வேலை, வயது, வருமானத்தைச் சேர்த்து மீண்டும் கேளுங்கள்.",
        "budget": "ஒவ்வொரு மாதமும்: வருமானம் ₹{income}, செலவு ₹{expenses}, EMI ₹{emi}. மீதம் ₹{left}. வருமானம் வந்தவுடன் ₹{save}-ஐ அவசரத் தேவைக்காகத் தனியே வையுங்கள்.",
        "budget_short": "நீங்கள் ஒவ்வொரு மாதமும் வருமானத்தை விட ₹{short} அதிகமாகச் செலவு செய்கிறீர்கள் (வருமானம் ₹{income}, செலவும் EMI-யும் ₹{out}). புதிய கடன் வாங்காதீர்கள், முதலில் பெரிய தேவையற்ற செலவைக் குறையுங்கள்.",
        "budget_ask": "உங்கள் மாத வருமானத்தையும் செலவையும் சொல்லுங்கள். எ.கா.: \"வருமானம் 20000, செலவு 15000\".",
        "score": "உங்கள் Arth Score {score}/100.",
        "document": "கையெழுத்திடும் முன் இவற்றைப் பாருங்கள்:\n1. மாதத் தொகை மட்டுமல்ல, மொத்தம் எவ்வளவு செலுத்த வேண்டும்.\n2. எல்லாக் கட்டணங்களும் அபராதங்களும்.\n3. இடையில் மூடுவதற்கு அல்லது ரத்து செய்வதற்கு உள்ள விதிகள்.\nஒவ்வொரு கட்டணத்தையும் எழுத்தில் கேளுங்கள்.",
        "general": "இப்போது இதற்கு முழுமையாகப் பதிலளிக்க முடியவில்லை. இவற்றில் உதவ முடியும்:\n1. ஒரு செய்தி மோசடியா என்று பார்ப்பது\n2. அரசுத் திட்டங்களைத் தேடுவது\n3. மாத பட்ஜெட் போடுவது\n4. கடனின் உண்மையான செலவைக் கணக்கிடுவது",
    },
    "te": {
        "scam": "⚠️ ఇది మోసంలా కనిపిస్తోంది.",
        "caution": "⚠️ జాగ్రత్తగా ఉండండి. ఈ సందేశంలో ప్రమాద సంకేతాలు ఉన్నాయి.",
        "secret": "ఇది OTP, PIN లేదా గుర్తింపు వివరాలు అడుగుతోంది.",
        "threat": "ఇది భయం లేదా తొందర చూపించి మీతో పని చేయించాలని చూస్తోంది.",
        "money": "ఇది డబ్బు లేదా పని ఆశ చూపుతోంది, లేదా ముందుగా ఫీజు అడుగుతోంది.",
        "link": "ఇది మీతో లింక్ తెరిపించాలని లేదా యాప్ వేయించాలని చూస్తోంది.",
        "steps": "ఏం చేయాలి:\n1. జవాబు ఇవ్వకండి, డబ్బు పంపకండి, ఏ లింక్ తెరవకండి.\n2. OTP, PIN లేదా CVV ఎవరికీ చెప్పకండి.\n3. ఇప్పటికే డబ్బు పంపి ఉంటే, వెంటనే 1930కి కాల్ చేసి మీ బ్యాంకుకు చెప్పండి. cybercrime.gov.in లో కూడా ఫిర్యాదు చేయవచ్చు.",
        "no_signs": "తెలిసిన మోసం సంకేతాలు కనిపించలేదు, కానీ దానివల్ల ఇది సురక్షితమని రుజువు కాదు. OTP లేదా PIN ఎప్పుడూ చెప్పకండి, డబ్బు పొందడానికి ఎప్పుడూ ఫీజు కట్టకండి. నిర్ధారించుకోవడానికి మీ కార్డుపై ఉన్న నంబర్‌కు కాల్ చేసి బ్యాంకును అడగండి.",
        "apr_high": "ఈ రుణం చాలా ఖరీదైనది: ఏడాదికి సుమారు {apr}%. ఒప్పుకునే ముందు బ్యాంకు లేదా RBIలో నమోదైన సంస్థతో పోల్చండి.",
        "apr": "ఈ రుణం ఖర్చు ఏడాదికి సుమారు {apr}%. ఒప్పుకునే ముందు ఇతర చోట్లతో పోల్చండి.",
        "loan_ask": "రుణం అసలు వార్షిక ఖర్చును నేను లెక్కించగలను. ఇలా రాయండి: \"రుణం ₹10,000, తిరిగి చెల్లింపు ₹12,000, 6 నెలలు\".",
        "scheme_one": "ఈ పథకం గురించి:",
        "schemes": "ఈ పథకాలను చూడవచ్చు:",
        "scheme_check": "మీకు అర్హత ఉందో లేదో ప్రభుత్వ వెబ్‌సైట్‌లో చూడండి. ఏజెంట్‌కు డబ్బు ఇవ్వకండి.",
        "scheme_none": "సరిపోయే పథకం ఇంకా దొరకలేదు. ప్రొఫైల్‌లో మీ పని, వయసు, ఆదాయం నింపి మళ్లీ అడగండి.",
        "budget": "ప్రతి నెలా: ఆదాయం ₹{income}, ఖర్చు ₹{expenses}, EMI ₹{emi}. మిగిలేది ₹{left}. ఆదాయం రాగానే ₹{save} అత్యవసరాల కోసం పక్కన పెట్టండి.",
        "budget_short": "మీరు ప్రతి నెలా సంపాదన కంటే ₹{short} ఎక్కువ ఖర్చు చేస్తున్నారు (ఆదాయం ₹{income}, ఖర్చు మరియు EMI ₹{out}). కొత్త రుణం తీసుకోకండి, ముందుగా అతిపెద్ద అనవసర ఖర్చును తగ్గించండి.",
        "budget_ask": "మీ నెలవారీ ఆదాయం, ఖర్చు చెప్పండి. ఉదా.: \"ఆదాయం 20000, ఖర్చు 15000\".",
        "score": "మీ Arth Score {score}/100.",
        "document": "సంతకం చేసే ముందు ఇవి చూడండి:\n1. నెలవారీ మొత్తం మాత్రమే కాదు, మొత్తం ఎంత కట్టాలో.\n2. అన్ని ఫీజులు, జరిమానాలు.\n3. మధ్యలో మూసివేయడానికి లేదా రద్దు చేయడానికి నియమాలు.\nప్రతి ఛార్జీని రాతపూర్వకంగా అడగండి.",
        "general": "ఇప్పుడు దీనికి పూర్తి సమాధానం ఇవ్వలేను. నేను వీటిలో సహాయం చేయగలను:\n1. ఒక సందేశం మోసమా కాదా చూడటం\n2. ప్రభుత్వ పథకాలు వెతకడం\n3. నెలవారీ బడ్జెట్ తయారు చేయడం\n4. రుణం అసలు ఖర్చు లెక్కించడం",
    },
    "ur": {
        "scam": "⚠️ یہ دھوکہ دہی لگتی ہے۔",
        "caution": "⚠️ ہوشیار رہیں۔ اس پیغام میں خطرے کی علامات ہیں۔",
        "secret": "اس میں OTP، PIN یا شناخت کی معلومات مانگی گئی ہیں۔",
        "threat": "یہ ڈر یا جلدی دکھا کر آپ سے کام کروانا چاہتا ہے۔",
        "money": "اس میں پیسے یا کام کا لالچ ہے، یا پہلے فیس مانگی گئی ہے۔",
        "link": "یہ آپ سے لنک کھلوانا یا ایپ ڈلوانا چاہتا ہے۔",
        "steps": "کیا کریں:\n1. جواب نہ دیں، پیسے نہ بھیجیں اور کوئی لنک نہ کھولیں۔\n2. OTP، PIN یا CVV کسی کو نہ بتائیں۔\n3. اگر پیسے بھیج چکے ہیں تو فوراً 1930 پر کال کریں اور اپنے بینک کو بتائیں۔ cybercrime.gov.in پر بھی شکایت کر سکتے ہیں۔",
        "no_signs": "مجھے دھوکہ دہی کی کوئی معروف علامت نہیں ملی، لیکن اس سے یہ ثابت نہیں ہوتا کہ پیغام محفوظ ہے۔ OTP یا PIN کبھی نہ بتائیں، اور پیسے پانے کے لیے کبھی فیس نہ دیں۔ یقین کرنے کے لیے اپنے کارڈ پر چھپے نمبر پر بینک کو کال کریں۔",
        "apr_high": "یہ قرض بہت مہنگا ہے: سال کا تقریباً {apr}%۔ ہاں کہنے سے پہلے بینک یا RBI میں رجسٹرڈ کمپنی سے موازنہ کریں۔",
        "apr": "اس قرض کا خرچ سال کا تقریباً {apr}% ہے۔ ہاں کہنے سے پہلے دوسری جگہوں سے موازنہ کریں۔",
        "loan_ask": "میں قرض کا اصل سالانہ خرچ نکال سکتا ہوں۔ اس طرح لکھیں: \"قرض ₹10,000، واپسی ₹12,000، 6 مہینے\"۔",
        "scheme_one": "اس اسکیم کے بارے میں:",
        "schemes": "یہ اسکیمیں دیکھ سکتے ہیں:",
        "scheme_check": "سرکاری ویب سائٹ پر دیکھ لیں کہ آپ اہل ہیں یا نہیں۔ کسی ایجنٹ کو پیسے نہ دیں۔",
        "scheme_none": "ابھی کوئی مناسب اسکیم نہیں ملی۔ پروفائل میں اپنا کام، عمر اور آمدنی بھریں اور پھر پوچھیں۔",
        "budget": "ہر مہینے: آمدنی ₹{income}، خرچ ₹{expenses}، EMI ₹{emi}۔ بچتے ہیں ₹{left}۔ آمدنی آتے ہی ₹{save} ہنگامی ضرورت کے لیے الگ رکھیں۔",
        "budget_short": "آپ ہر مہینے کمائی سے ₹{short} زیادہ خرچ کر رہے ہیں (آمدنی ₹{income}، خرچ اور EMI ₹{out})۔ نیا قرض نہ لیں، اور پہلے سب سے بڑا غیر ضروری خرچ کم کریں۔",
        "budget_ask": "اپنی مہینے کی آمدنی اور خرچ بتائیں۔ جیسے: \"آمدنی 20000، خرچ 15000\"۔",
        "score": "آپ کا Arth Score {score}/100 ہے۔",
        "document": "دستخط کرنے سے پہلے یہ دیکھیں:\n1. کل کتنے پیسے دینے ہوں گے، صرف مہینے کی رقم نہیں۔\n2. تمام فیس اور جرمانے۔\n3. درمیان میں بند یا منسوخ کرنے کے اصول۔\nہر چارج تحریری طور پر مانگیں۔",
        "general": "میں ابھی اس کا پورا جواب نہیں دے سکتا۔ میں ان میں مدد کر سکتا ہوں:\n1. کوئی پیغام دھوکہ ہے یا نہیں، یہ جانچنا\n2. سرکاری اسکیمیں ڈھونڈنا\n3. مہینے کا بجٹ بنانا\n4. قرض کا اصل خرچ نکالنا",
    },
}

_BENEFITS = {
    "hi": {
        "PM_KISAN": "पात्र किसान परिवारों को साल में ₹6,000", "PMFBY": "फसल खराब होने पर बीमा",
        "KCC": "खेती के लिए बैंक से कम समय का लोन", "E_SHRAM": "असंगठित कामगारों का पंजीकरण",
        "APY": "60 की उम्र के बाद तय पेंशन", "PMJJBY": "कम प्रीमियम में जीवन बीमा", "PMSBY": "कम प्रीमियम में दुर्घटना बीमा",
        "SUKANYA": "10 साल से छोटी बेटी के लिए बचत खाता", "NPS_VATSALYA": "बच्चे के लिए पेंशन बचत खाता",
        "UDID": "दिव्यांग पहचान पत्र", "ADIP": "दिव्यांगों के लिए सहायक उपकरण", "PM_SVANIDHI": "रेहड़ी-पटरी वालों के लिए काम चलाने का लोन",
    },
    "mr": {
        "PM_KISAN": "पात्र शेतकरी कुटुंबांना वर्षाला ₹6,000", "PMFBY": "पिकाचे नुकसान झाल्यास विमा",
        "KCC": "शेतीसाठी बँकेचे अल्पमुदतीचे कर्ज", "E_SHRAM": "असंघटित कामगारांची नोंदणी",
        "APY": "वयाच्या 60 नंतर ठरलेली पेन्शन", "PMJJBY": "कमी हप्त्यात जीवन विमा", "PMSBY": "कमी हप्त्यात अपघात विमा",
        "SUKANYA": "10 वर्षांखालील मुलीसाठी बचत खाते", "NPS_VATSALYA": "मुलांसाठी पेन्शन बचत खाते",
        "UDID": "दिव्यांग ओळखपत्र", "ADIP": "दिव्यांगांसाठी सहाय्यक उपकरणे", "PM_SVANIDHI": "फेरीवाल्यांसाठी व्यवसाय कर्ज",
    },
}

_SCORE_TIPS = {
    "hi": {
        "cashflow_stability": "अगले 7 दिन अपनी आय और खर्च लिखें।",
        "risk_protection": "एक हफ्ते के खर्च जितना आपातकालीन पैसा जोड़ना शुरू करें।",
        "debt_health": "नया लोन लेने से पहले हर लोन की EMI और ब्याज लिख लें।",
        "financial_awareness": "प्रोफ़ाइल की बाकी जानकारी भरें, और OTP या PIN किसी को न बताएं।",
        "habit_progress": "आय आते ही थोड़ी रकम बचाएं।",
    },
    "mr": {
        "cashflow_stability": "पुढचे 7 दिवस तुमचे उत्पन्न आणि खर्च लिहून ठेवा.",
        "risk_protection": "एका आठवड्याच्या खर्चाइतके पैसे अडचणीसाठी साठवायला सुरुवात करा.",
        "debt_health": "नवीन कर्ज घेण्याआधी प्रत्येक कर्जाचा EMI आणि व्याज लिहून ठेवा.",
        "financial_awareness": "प्रोफाइलमधील उरलेली माहिती भरा, आणि OTP किंवा PIN कोणालाही सांगू नका.",
        "habit_progress": "उत्पन्न येताच थोडी रक्कम वाचवा.",
    },
}

_SCHEME_NAMES = {
    "PM_KISAN": ["pm kisan", "pm-kisan", "pmkisan", "kisan samman", "पीएम किसान", "पीएम-किसान", "किसान सम्मान", "किसान सन्मान",
                 "পিএম কিষান", "পিএম কিষাণ", "પીએમ કિસાન", "ਪੀਐਮ ਕਿਸਾਨ", "ਪੀਐੱਮ ਕਿਸਾਨ", "பிஎம் கிசான்", "பி.எம். கிசான்",
                 "పీఎం కిసాన్", "పిఎం కిసాన్", "پی ایم کسان"],
    "PMFBY": ["pmfby", "fasal bima", "crop insurance", "फसल बीमा", "पीक विमा"],
    "KCC": ["kcc", "kisan credit card", "किसान क्रेडिट कार्ड"],
    "E_SHRAM": ["e-shram", "eshram", "e shram", "ई-श्रम", "ई श्रम"],
    "APY": ["apy", "atal pension", "अटल पेंशन", "अटल पेन्शन"],
    "PMJJBY": ["pmjjby", "jeevan jyoti", "जीवन ज्योति", "जीवन ज्योती"],
    "PMSBY": ["pmsby", "suraksha bima", "सुरक्षा बीमा", "सुरक्षा विमा"],
    "SUKANYA": ["sukanya", "सुकन्या", "সুকন্যা", "સુકન્યા", "ਸੁਕੰਨਿਆ", "சுகன்யா", "సుకన్య", "سکنیا"],
    "NPS_VATSALYA": ["vatsalya", "वात्सल्य"],
    "UDID": ["udid", "यूडीआईडी"],
    "ADIP": ["adip"],
    "PM_SVANIDHI": ["svanidhi", "swanidhi", "स्वनिधि", "स्वनिधी"],
}

_LOAN_WORDS = [
    "loan", "debt", "interest", "udhaar", "karz", "लोन", "कर्ज", "क़र्ज़", "ब्याज", "व्याज", "ঋণ", "লোন", "લોન", "વ્યાજ", "ਲੋਨ", "ਕਰਜ਼",
    "கடன்", "వడ్డీ", "రుణ", "అప్పు", "లోన్", "قرض", "لون", "سود",
]


def is_about_a_loan(text: str) -> bool:
    """Return True when the message mentions a loan, debt or interest."""
    return has_any(normalise(text), _LOAN_WORDS)


def build_reply(state: dict[str, Any]) -> str:
    """Write one short reply about what the user asked, in their language."""
    language = state.get("language", "en")
    language = {"as": "bn"}.get(language, language)
    language = language if language in PHRASES else "en"
    phrase = PHRASES[language]
    outputs = state.get("agent_outputs", {})
    raw = normalise(state.get("raw_input", ""))
    intent = state.get("intent", "general")
    prahari = outputs.get("prahari") or {}

    apr = prahari.get("apr_info") or {}
    loan_cost = ""
    if apr.get("apr_pct") is not None:
        loan_cost = phrase["apr_high" if apr.get("predatory_warning") else "apr"].format(apr=f"{apr['apr_pct']:,.0f}")

    flags = {str(flag).lower().replace(" ", "_") for flag in prahari.get("red_flags") or []}
    if prahari.get("scam_detected") or flags:
        reasons = [phrase[key] for key, names in _REASONS.items() if names & flags]
        heading = phrase["scam" if prahari.get("scam_detected") else "caution"]
        return "\n\n".join(part for part in [" ".join([heading, *reasons]), loan_cost, phrase["steps"]] if part)
    if loan_cost:
        return loan_cost
    if intent == "scam_check":
        return phrase["no_signs"]
    if intent in ("document", "decode", "saaf_bolna") or state.get("has_media"):
        return phrase["document"]

    named = _named_schemes(raw)
    if named or intent in ("scheme", "fasal"):
        return _scheme_reply(phrase, language, named, state.get("scheme_matches") or [])
    if intent in ("plan", "budget", "income_flex"):
        if is_about_a_loan(raw):
            return phrase["loan_ask"]
        return _budget_reply(phrase, state.get("user_profile") or {})
    score = (outputs.get("vivek") or {}).get("arth_score") or {}
    if intent == "score" and score.get("score") is not None:
        return _score_reply(phrase, language, score)
    return phrase["general"]


def _named_schemes(text: str) -> list[dict[str, Any]]:
    from tools.scheme_matcher import SCHEMES

    return [scheme for scheme in SCHEMES if has_any(text, _SCHEME_NAMES.get(scheme["id"], []))]


def _scheme_reply(phrase: dict[str, str], language: str, named: list[dict[str, Any]], matches: list[dict[str, Any]]) -> str:
    schemes = (named or matches)[:3]
    if not schemes:
        return phrase["scheme_none"]
    lines = []
    for scheme in schemes:
        scheme_id = scheme.get("scheme_id") or scheme.get("id", "")
        benefit = scheme.get("benefit", "").rstrip(".") if language == "en" else _BENEFITS.get(language, {}).get(scheme_id, "")
        lines.append(f"• {scheme['name']}" + (f": {benefit}" if benefit else "") + f"\n  {scheme['apply_url']}")
    heading = phrase["scheme_one" if len(named) == 1 else "schemes"]
    return "\n".join([heading, *lines]) + "\n\n" + phrase["scheme_check"]


def _budget_reply(phrase: dict[str, str], profile: dict[str, Any]) -> str:
    income, expenses, emi = (_number(profile.get(key)) for key in ("monthly_income_inr", "monthly_expenses_inr", "monthly_debt_emi_inr"))
    if income <= 0 or expenses <= 0:
        return phrase["budget_ask"]
    left = income - expenses - emi
    if left < 0:
        return phrase["budget_short"].format(short=f"{-left:,.0f}", income=f"{income:,.0f}", out=f"{expenses + emi:,.0f}")
    save = min(left * 0.5, income * 0.1)
    return phrase["budget"].format(
        income=f"{income:,.0f}", expenses=f"{expenses:,.0f}", emi=f"{emi:,.0f}", left=f"{left:,.0f}", save=f"{save:,.0f}",
    )


def _score_reply(phrase: dict[str, str], language: str, score: dict[str, Any]) -> str:
    reply = phrase["score"].format(score=f"{score['score']:g}")
    dimensions = score.get("dimensions") or {}
    tip = str(score.get("next_best_action") or "") if language == "en" else ""
    if language in _SCORE_TIPS and dimensions:
        tip = _SCORE_TIPS[language].get(min(dimensions, key=lambda key: dimensions[key]), "")
    return f"{reply} {tip}".strip()


def _number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
