"""Tests for the app when no LLM answers: language, scam rules, amounts and replies."""

from __future__ import annotations

import string
import unittest
from unittest.mock import patch

from agents.sutradhar import _classify_locally, _detect_language
from core.graph import build_graph
from core.replies import PHRASES, REPLY_LANGUAGES, read_monthly_amounts
from tools.scam_engine import run_scam_detection

SCAMS = {
    "en": "Your KYC has expired and your account will be blocked today. Share the OTP now.",
    "hi": "आपका बैंक खाता आज बंद हो जाएगा। तुरंत ओटीपी बताएं।",
    "mr": "तुमचे बँक खाते आज बंद होईल. लगेच OTP सांगा.",
    "bn": "আপনার ব্যাঙ্ক অ্যাকাউন্ট আজ বন্ধ হয়ে যাবে। এখনই ওটিপি পাঠান।",
    "gu": "તમારું બેંક ખાતું આજે બંધ થઈ જશે. તરત OTP મોકલો.",
    "pa": "ਤੁਹਾਡਾ ਬੈਂਕ ਖਾਤਾ ਅੱਜ ਬੰਦ ਹੋ ਜਾਵੇਗਾ। ਤੁਰੰਤ OTP ਭੇਜੋ।",
    "ta": "உங்கள் வங்கி கணக்கு இன்று முடக்கப்படும். உடனே OTP ஐ அனுப்பவும்.",
    "te": "మీ బ్యాంక్ ఖాతా ఈరోజు బ్లాక్ అవుతుంది. వెంటనే OTP పంపండి.",
    "ur": "آپ کا بینک اکاؤنٹ آج بند ہو جائے گا۔ فوراً OTP بھیجیں۔",
}
LOTTERIES = {
    "bn": "আপনি 25 লাখ টাকার লটারি জিতেছেন।",
    "gu": "તમે 25 લાખની લોટરી જીત્યા છો.",
    "pa": "ਤੁਸੀਂ 25 ਲੱਖ ਦੀ ਲਾਟਰੀ ਜਿੱਤੀ ਹੈ।",
    "ta": "நீங்கள் 25 லட்சம் லாட்டரி வென்றுள்ளீர்கள்.",
    "te": "మీరు 25 లక్షల లాటరీ గెలుచుకున్నారు.",
    "ur": "آپ نے 25 لاکھ کی لاٹری جیت لی ہے۔",
}
HARMLESS = {
    "hi": "मुझे हर महीने पैसे बचाने हैं, कैसे शुरू करूं?",
    "mr": "मला दर महिन्याला पैसे वाचवायचे आहेत.",
    "bn": "আমি প্রতি মাসে টাকা জমাতে চাই।",
    "gu": "મારે દર મહિને પૈસા બચાવવા છે.",
    "pa": "ਮੈਂ ਹਰ ਮਹੀਨੇ ਪੈਸੇ ਬਚਾਉਣਾ ਚਾਹੁੰਦਾ ਹਾਂ।",
    "ta": "நான் ஒவ்வொரு மாதமும் பணம் சேமிக்க விரும்புகிறேன்.",
    "te": "నేను ప్రతి నెలా డబ్బు ఆదా చేయాలనుకుంటున్నాను.",
    "ur": "میں ہر مہینے پیسے بچانا چاہتا ہوں۔",
}


class TestPhrases(unittest.TestCase):
    def test_every_language_has_every_phrase_with_the_same_fields(self):
        def fields(text: str) -> set[str]:
            return {name for _, name, _, _ in string.Formatter().parse(text) if name}

        self.assertEqual(set(PHRASES), set(REPLY_LANGUAGES))
        for language, phrases in PHRASES.items():
            self.assertEqual(set(phrases), set(PHRASES["en"]), language)
            for key, text in phrases.items():
                self.assertEqual(fields(text), fields(PHRASES["en"][key]), f"{language} {key}")

    def test_phrases_are_written_in_their_own_language(self):
        for language, phrases in PHRASES.items():
            for key in ("steps", "no_signs", "general", "document", "budget_ask", "scheme_none"):
                self.assertEqual(_detect_language(phrases[key], language), language, f"{language} {key}")


class TestLanguageAndScams(unittest.TestCase):
    def test_language_is_detected_from_the_message(self):
        for language, text in {**SCAMS}.items():
            self.assertEqual(_detect_language(text), language)
        self.assertEqual(_detect_language("mera paisa kaise bachega"), "hi")

    def test_profile_language_settles_hindi_or_marathi(self):
        self.assertEqual(_detect_language("बजट", "mr"), "mr")
        self.assertEqual(_detect_language("बजट", "ta"), "hi")

    def test_otp_scam_is_caught_in_every_language(self):
        for language, text in SCAMS.items():
            result = run_scam_detection(text)
            self.assertGreaterEqual(result["confidence"], 0.72, language)
            self.assertIn("Otp Request", result["flags"], language)

    def test_lottery_scam_is_caught(self):
        for language, text in LOTTERIES.items():
            self.assertGreaterEqual(run_scam_detection(text)["confidence"], 0.72, language)

    def test_harmless_messages_have_no_flags(self):
        for language, text in HARMLESS.items():
            self.assertEqual(run_scam_detection(text)["flags"], [], language)

    def test_wanting_to_close_an_account_is_not_a_threat(self):
        for text in ("আমি আমার অ্যাকাউন্ট বন্ধ করতে চাই", "ਮੈਂ ਆਪਣਾ ਖਾਤਾ ਬੰਦ ਕਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ", "میں اپنا اکاؤنٹ بند کرنا چاہتا ہوں"):
            self.assertEqual(run_scam_detection(text)["flags"], [], text)

    def test_warning_signs_on_different_lines_are_joined(self):
        self.assertIn("Otp Request", run_scam_detection("Your OTP is needed.\nPlease share it")["flags"])


class TestAmountsAndIntent(unittest.TestCase):
    def test_income_and_expenses_are_read(self):
        cases = [
            "My monthly income is 20000 rupees and my family expenses are 15000 rupees.",
            "I earn 20k and spend 15k", "मेरी आय 20,000 और खर्च 15,000 है", "माझे उत्पन्न 20 हजार आणि खर्च 15 हजार आहे",
            "আমার আয় 20000, খরচ 15000", "வருமானம் 20000, செலவு 15000", "ఆదాయం 20000, ఖర్చు 15000", "آمدنی 20000، خرچ 15000",
            "આવક 20000, ખર્ચ 15000", "ਆਮਦਨ 20000, ਖਰਚਾ 15000",
        ]
        for text in cases:
            self.assertEqual(read_monthly_amounts(text), {"monthly_income_inr": 20000, "monthly_expenses_inr": 15000}, text)

    def test_daily_amounts_and_unrelated_numbers_are_ignored(self):
        self.assertEqual(read_monthly_amounts("Earn Rs 5000 daily"), {})
        self.assertEqual(read_monthly_amounts("Call 9876543210 about the scheme"), {})

    def test_words_inside_other_words_do_not_set_the_intent(self):
        self.assertEqual(_classify_locally("What will happen to shopping prices?", "en")["intent"], "general")
        self.assertEqual(_classify_locally("Where do I get a loan?", "en")["intent"], "plan")


class TestConversation(unittest.TestCase):
    """Run the whole agent graph with no LLM."""

    def setUp(self):
        for target in ("core.llm.BEDROCK_MODEL_ID",):
            patcher = patch(target, "")
            patcher.start()
            self.addCleanup(patcher.stop)
        for target in ("tools.aws_tools._get_dynamodb", "tools.aws_tools._get_sqs"):
            patcher = patch(target, return_value=None)
            patcher.start()
            self.addCleanup(patcher.stop)
        saver = patch("core.memory.upsert_user_profile", side_effect=lambda user_id, updates: {**self.profile, **updates})
        saver.start()
        self.addCleanup(saver.stop)
        self.profile: dict = {}

    def ask(self, text: str, **profile) -> dict:
        self.profile = profile
        return build_graph().invoke({
            "user_id": "reply-test", "raw_input": text, "language": profile.get("language", "hi"), "intent": "",
            "agent_outputs": {}, "final_response": "", "user_profile": dict(profile), "ocr_extracted_text": text,
        })

    def test_scam_reply_is_in_the_users_language(self):
        for language, text in SCAMS.items():
            result = self.ask(text)
            reply = result["final_response"]
            self.assertTrue(result["scam_detected"], language)
            self.assertTrue(reply.startswith(PHRASES[language]["scam"]), language)
            self.assertIn(PHRASES[language]["secret"], reply)
            self.assertIn("1930", reply)
            self.assertNotIn("Otp Request", reply)

    def test_scheme_question_gets_only_that_scheme(self):
        reply = self.ask("What is the PM-KISAN yojana?")["final_response"]
        self.assertIn("6,000", reply)
        self.assertIn("https://pmkisan.gov.in", reply)
        self.assertNotIn("Arth Score", reply)
        self.assertEqual(reply.count("•"), 1)

    def test_budget_uses_the_numbers_in_the_message(self):
        reply = self.ask("माझे उत्पन्न 20000 आणि खर्च 15000 आहे. बजेट सांगा.")["final_response"]
        self.assertIn("₹20,000", reply)
        self.assertIn("₹5,000", reply)

    def test_budget_asks_when_income_is_unknown(self):
        result = self.ask("मला महिन्याचे बजेट बनवायचे आहे")
        self.assertEqual(result["final_response"], PHRASES["mr"]["budget_ask"])
        self.assertNotIn("₹0", result["final_response"])

    def test_overspending_is_pointed_out(self):
        reply = self.ask("Make my budget", monthly_income_inr=10000, monthly_expenses_inr=9000, monthly_debt_emi_inr=3000)["final_response"]
        self.assertIn("₹2,000 more than you earn", reply)

    def test_loan_cost_is_worked_out(self):
        reply = self.ask("Loan of Rs 10,000, I repay Rs 12,000 in 6 months")["final_response"]
        self.assertIn("44% a year", reply)

    def test_other_questions_say_what_the_app_can_do(self):
        for text, language in (("Tell me about gold prices", "en"), ("தங்கம் விலை பற்றி சொல்லுங்கள்", "ta")):
            self.assertTrue(self.ask(text)["final_response"].startswith(PHRASES[language]["general"]), language)

    def test_local_replies_get_no_english_disclaimer(self):
        self.assertNotIn("SEBI", self.ask("hello")["final_response"])

    def test_a_safe_looking_message_is_never_called_safe(self):
        reply = self.ask("Is this message fraud? Your parcel arrives tomorrow.")["final_response"]
        self.assertIn("does not prove it is safe", reply)

    def test_scam_numbers_do_not_change_the_profile(self):
        result = self.ask("Work from home job, salary 50000 monthly. Pay registration fee 500.")
        self.assertNotIn("monthly_income_inr", result["user_profile"])


if __name__ == "__main__":
    unittest.main()
