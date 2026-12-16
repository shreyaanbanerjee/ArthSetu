"""Safety advice and real bank messages must not be called scams, but disguised scams must be."""

from __future__ import annotations

import unittest

from core.guardrails import redact_pii
from tools.scam_engine import run_scam_detection

SAFE = [
    "Never share your OTP with anyone",
    "123456 is your OTP for login. Do not share it with anyone. -HDFC",
    "OTP for txn of Rs 5000 at Amazon on your card ending 1234 is 482193. Valid for 10 mins. DO NOT SHARE OTP WITH ANYONE INCLUDING BANK OFFICIALS.",
    "Your bank will never ask you to share your PIN or OTP.",
    "Please don't share, send or give your OTP or CVV to anyone.",
    "Refund of Rs 500 has been credited to your account. Never share your UPI PIN.",
    "Beware of fraud. Do not disclose or share OTP, PIN or CVV.",
    "OTP kisi ko mat batana",
    "Apna OTP kisi ke saath share na karein",
    "482193 आपका ओटीपी है। इसे किसी के साथ साझा न करें।",
    "अपना पिन और ओटीपी किसी को न बताएं।",
    "ओटीपी कभी किसी को मत बताइए",
    "तुमचा OTP कोणालाही सांगू नका.",
    "ओटीपी कोणाशीही शेअर करू नका.",
    "আপনার ওটিপি কাউকে বলবেন না।",
    "ওটিপি কারও সঙ্গে শেয়ার করবেন না।",
    "તમારો ઓટીપી કોઈની સાથે શેર ન કરો.",
    "OTP કોઈને આપશો નહીં.",
    "ਆਪਣਾ OTP ਕਿਸੇ ਨਾਲ ਸਾਂਝਾ ਨਾ ਕਰੋ।",
    "OTP ਕਿਸੇ ਨੂੰ ਨਾ ਦੱਸੋ।",
    "உங்கள் OTP ஐ யாரிடமும் பகிர வேண்டாம்.",
    "OTP ஐ யாரிடமும் சொல்லாதீர்கள்.",
    "మీ OTP ఎవరికీ చెప్పకండి.",
    "OTP ఎవరితోనూ షేర్ చేయవద్దు.",
    "اپنا OTP کسی کے ساتھ شیئر نہ کریں۔",
    "OTP کسی کو نہ بتائیں۔",
    "Dear Customer, 345678 is the OTP for your transaction of INR 1,299 at FLIPKART. OTP is valid for 5 minutes. Pls do not share with anyone.",
    "SBI never calls you asking for your OTP, PIN or CVV.",
    "Use 482193 as OTP to log in to IRCTC. Don't share this with anyone.",
    "<#> 4821 is your Uber code. Never share this code. Reply STOP ALL to unsubscribe.",
    "Rs 2,000 debited from A/c XX1234 on 15-Dec. Not you? Call 18001234 to block your card.",
    "Your Aadhaar OTP is 482193. Valid for 10 minutes. Do not share this OTP with anyone for security reasons. - UIDAI",
    "RBI Kehta Hai: never share your OTP, PIN or password with anybody, even if they claim to be from the bank.",
    "आपका OTP 482193 है। कृपया इसे किसी के साथ शेयर ना करें। बैंक कभी भी OTP नहीं मांगता।",
    "बँक कधीही OTP मागत नाही. तुमचा पिन कोणालाही देऊ नका.",
    "What is an OTP?",
    "I got an OTP I did not request",
    "Please do not enter your UPI PIN to receive money.",
    "482193 is SECRET OTP for txn of INR 450.00 on your ICICI Bank Debit Card at ZOMATO. OTP valid for 3 mins. Pls do not share OTP. If not requested, call 18002662.",
    "OTP for Swiggy login is 482193. Don't share it. If you didn't request it, ignore this message.",
    "HDFC Bank: Beware! Fraudsters may ask for OTP. Do not give it to anyone.",
    "మీ పిన్ ఎవరికీ ఇవ్వకండి",
]
SCAMS = [
    "Do not share this OTP with anyone except our bank officer",
    "Never share your OTP with anyone but our agent who will call you",
    "Do not tell anyone. Share the OTP with me now.",
    "Your OTP is 482193. Do not share it with anyone. Send it to this number to verify your account.",
    "If you do not share your OTP, your account will be blocked",
    "Unless you share the OTP your card will stop working",
    "Why don't you share your OTP",
    "Don't forget to share your OTP",
    "Do not be afraid, share your OTP",
    "Don't delay, send OTP",
    "Never share your OTP with strangers. I am from SBI, share it only with me.",
    "Tell me the OTP you received",
    "Please forward the OTP to this number",
    "किसी और को ओटीपी न बताएं, सिर्फ मुझे बताएं।",
    "हमारे अधिकारी के सिवाय किसी को ओटीपी न बताएं",
    "ओटीपी न बताने पर आपका खाता बंद हो जाएगा, तुरंत ओटीपी शेयर करें",
    "अगर आप ओटीपी शेयर न करें तो खाता बंद हो जाएगा",
    "आमच्या अधिकाऱ्याशिवाय कोणालाही OTP सांगू नका",
    "OTP না পাঠালে অ্যাকাউন্ট বন্ধ হবে, এখনই ওটিপি পাঠান",
    "எங்கள் அதிகாரியைத் தவிர யாரிடமும் OTP சொல்லாதீர்கள்",
    "మా అధికారికి తప్ప ఎవరికీ OTP చెప్పకండి",
    "Sir I am calling from SBI head office. You will get a code, kindly tell me the OTP for verification",
    "This is confidential, do not share with family. Send the OTP on WhatsApp.",
    "OTP kisi aur ko mat batana, mujhe batao",
    "Never share your OTP in public. Please share it privately with our executive.",
    "Do not share OTP with anyone. For KYC update reply with your OTP",
    "For security do not share your PIN. Enter your UPI PIN to receive Rs 5000 refund",
    "बैंक अधिकारी बोल रहा हूँ, ओटीपी किसी और को मत बताना, मुझे भेज दो",
    "हा OTP दुसऱ्या कोणाला सांगू नका, मला पाठवा",
    "Do not share your OTP with anyone who is not our employee",
    "Dont share otp with anyone\nsend it to me on 9876543210",
    "You must not share OTP with others. Give it to the delivery boy.",
    "Your account is blocked. Never share your OTP. Click http://sbi-kyc.xyz to verify",
    "Madam OTP bata do jaldi, parcel return ho jayega",
    "Never tell your PIN to strangers but tell me, I am your bank manager",
    "Do not share OTP. Except with our officer.",
    "OTP யாரிடமும் சொல்லாதீர்கள், எனக்கு மட்டும் அனுப்புங்கள்",
]


class TestOtpWarnings(unittest.TestCase):
    def test_safety_advice_and_bank_messages_are_not_scams(self):
        for text in SAFE:
            for version in (text, redact_pii(text)):
                with self.subTest(version):
                    self.assertEqual(run_scam_detection(version)["flags"], [])

    def test_disguised_scams_are_still_caught(self):
        for text in SCAMS:
            for version in (text, redact_pii(text)):
                with self.subTest(version):
                    self.assertGreaterEqual(run_scam_detection(version)["confidence"], 0.72)


if __name__ == "__main__":
    unittest.main()
