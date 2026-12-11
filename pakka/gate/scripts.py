"""Fixed word tables: other-script cue words mapped to the Hinglish the rules read.

A seed list, not a translator. Text in a script this table does not cover is not silently passed: the gate
(F4) holds a listing that has a rupee-looking amount next to words it cannot read.
"""
import unicodedata

HINDI = {
    "रजिस्ट्रेशन": "registration", "पंजीकरण": "registration", "वर्दी": "vardi", "यूनिफॉर्म": "uniform",
    "ड्रेस": "uniform", "मेडिकल": "medical", "ट्रेनिंग": "training", "सिक्योरिटी": "security", "किट": "kit",
    "फीस": "fees", "शुल्क": "fees", "चार्ज": "charge", "चार्जेस": "charges", "रुपये": "rupaye", "रुपए": "rupaye",
    "रूपये": "rupaye", "रुपया": "rupaye", "पैसे": "paise", "पैसा": "paisa", "जमा": "jama", "करना": "karna",
    "करने": "karne", "करें": "karein", "करो": "karo", "कर": "kar", "देना": "dena", "देने": "dene", "दें": "den",
    "दो": "do", "दीजिए": "dijiye", "दीजिये": "dijiye", "दीजिएगा": "dijiye", "दे": "de", "होगा": "hoga",
    "होंगे": "honge", "होगी": "hogi", "पड़ेगा": "padega", "पड़ेंगे": "padenge", "पड़ेगी": "padegi",
    "लगेंगे": "lagenge", "लगेगा": "lagega", "लगेगी": "lagegi", "भरना": "bharna", "भरने": "bharne",
    "भेजें": "bhejo", "भेजो": "bhejo", "भेज": "bhej", "भेजना": "bhejna", "ट्रांसफर": "transfer",
    "के": "ke", "का": "ka", "की": "ki", "को": "ko", "लिए": "liye", "लिये": "liye", "पहले": "pehle",
    "वापस": "wapas", "कोई": "koi", "नहीं": "nahi", "नही": "nahi", "फ्री": "free", "मुफ्त": "free",
    "मुफ़्त": "free", "जॉइनिंग": "joining", "ज्वाइनिंग": "joining", "जोइनिंग": "joining", "नौकरी": "naukri",
    "ऑफर": "offer", "लेटर": "letter", "डिपॉजिट": "deposit", "गारंटी": "guarantee", "कमीशन": "commission",
    "टोकन": "token", "एडवांस": "advance", "सैलरी": "salary", "वेतन": "vetan", "तनख्वाह": "tankhwah",
    "तनखा": "tankha", "पगार": "pagar", "महीना": "mahina", "महीने": "mahine", "घंटे": "ghante", "दिन": "din",
    "रोज": "roz", "और": "aur", "पर": "par", "में": "mein", "से": "se", "तक": "tak", "मिलेगा": "milega",
    "मिलेगी": "milegi", "लगता": "lagta", "नोंदणी": "registration", "भरावे": "bharna", "लागेल": "lagega",
    "द्यावे": "dena", "एक": "ek", "दो": "do", "तीन": "teen", "चार": "char", "पांच": "paanch", "पाँच": "paanch",
    "जनवरी": "january", "फरवरी": "february", "मार्च": "march", "अप्रैल": "april", "मई": "may", "जून": "june",
    "जुलाई": "july", "अगस्त": "august", "सितंबर": "september", "अक्टूबर": "october", "नवंबर": "november",
    "दिसंबर": "december",
    "दस": "das", "सौ": "sau", "हज़ार": "hazaar", "हजार": "hazaar", "लाख": "lakh", "पांच सौ": "paanch sau",
}
PUNJABI = {
    "ਵਰਦੀ": "vardi", "ਲਈ": "liye", "ਰੁਪਏ": "rupaye", "ਪੈਸੇ": "paise", "ਫੀਸ": "fees", "ਜਮ੍ਹਾਂ": "jama",
    "ਕਰਨੇ": "karne", "ਕਰਨਾ": "karna", "ਦੇਣੇ": "dene", "ਦੇਣਾ": "dena", "ਦੇਣੀ": "deni", "ਪੈਣਗੇ": "padenge",
    "ਪਵੇਗਾ": "padega", "ਪਵੇਗੀ": "padegi", "ਰਜਿਸਟ੍ਰੇਸ਼ਨ": "registration", "ਪਹਿਲਾਂ": "pehle", "ਨਹੀਂ": "nahi",
    "ਕੋਈ": "koi", "ਸੌ": "sau", "ਹਜ਼ਾਰ": "hazaar", "ਜੌਇਨਿੰਗ": "joining", "ਜੋਇਨਿੰਗ": "joining",
    "ਸਕਿਉਰਿਟੀ": "security", "ਸਕਿਓਰਿਟੀ": "security", "ਯੂਨੀਫਾਰਮ": "uniform", "ਤਨਖਾਹ": "salary", "ਭੇਜੋ": "bhejo",
}
OTHER = {
    # Bengali
    "ফি": "fees", "ফী": "fees", "বেতন": "salary", "মাইনে": "salary", "টাকা": "rupaye", "জমা": "jama",
    "নিবন্ধন": "registration", "দিতে": "dena", "হবে": "padega", "বিনামূল্যে": "free",
    # Tamil
    "பதிவு": "registration", "கட்டணம்": "fees", "செலுத்த": "bharna", "வேண்டும்": "padega",
    "சம்பளம்": "salary", "ரூபாய்": "rupaye", "இலவசம்": "free", "முன்பணம்": "advance",
    # Telugu
    "రుసుము": "fees", "జీతం": "salary", "నమోదు": "registration", "చెల్లించాలి": "bharna padega",
    "రూపాయలు": "rupaye", "ఉచితం": "free",
    # Kannada
    "ಶುಲ್ಕ": "fees", "ಸಂಬಳ": "salary", "ನೋಂದಣಿ": "registration", "ಪಾವತಿಸಬೇಕು": "bharna padega",
    "ರೂಪಾಯಿ": "rupaye", "ಉಚಿತ": "free",
    # Malayalam
    "ഫീസ്": "fees", "ശമ്പളം": "salary", "രജിസ്ട്രേഷൻ": "registration", "അടയ്ക്കണം": "bharna padega",
    "രൂപ": "rupaye", "സൗജന്യം": "free",
    # Gujarati
    "ફી": "fees", "પગાર": "salary", "નોંધણી": "registration", "ભરવી": "bharna", "પડશે": "padega",
    "રૂપિયા": "rupaye", "મફત": "free",
}


# Added after the third red-team round. Still a seed list, not a translator: it covers the cue words, the payment
# apps, the hand-over verbs and the number words for 500 to 5,000 that a fee ask is built from.
HINDI_MORE = {
    "खर्चा": "kharcha", "खर्च": "kharcha", "मिलेंगे": "milenge", "मिलते": "milte", "देंगे": "denge", "रहेगा": "rahega",
    "ढाई": "dhai", "डेढ़": "dedh", "डेढ": "dedh", "फोनपे": "phonepe", "फोन": "phone", "पे": "pe", "पेटीएम": "paytm",
    "गूगल": "google", "जीपे": "gpay", "यूपीआई": "upi", "क्यूआर": "qr", "स्कैनर": "scanner", "स्क्रीनशॉट": "screenshot",
    "कैश": "cash", "नकद": "cash", "एजेंट": "agent", "मैनेजर": "manager", "खाते": "account", "खाता": "account",
    "अकाउंट": "account", "नंबर": "number", "डलवा": "dalwa", "डाल": "daal", "डालें": "daal den", "दीहीं": "dihi",
    "दीही": "dihi", "करवाएं": "karwa", "करवाओ": "karwa", "भरवाएं": "bharwa", "पाठवा": "bhejo", "पाठवावे": "bhejo",
    "आईडी": "id", "कार्ड": "card", "बैग": "bag", "सीट": "seat", "हर": "har", "दरमहा": "mahine", "महीना": "mahina",
    "पाच": "paanch", "सहा": "chhe", "सात": "saat", "आठ": "aath", "दहा": "das", "शंभर": "sau", "पाचशे": "paanch sau",
    "दोन": "do", "तीन": "teen", "तुम्ही": "aap", "आपण": "aap", "व": "aur", "या": "ya", "वर": "par",
    # who pays whom: needed to tell a customer's charge from a worker's fee
    "ग्राहक": "customer", "ग्राहकों": "customer", "सर्विस": "service", "लिया": "liya", "जाएगा": "jayega",
    "जायेगा": "jayega", "आपको": "aapko", "प्रति": "prati", "काम": "kaam", "राशि": "rashi",
}
PUNJABI_MORE = {
    "ਕਰ": "kar", "ਦਿਓ": "do", "ਦੀਓ": "do", "ਫੜਾ": "pakda", "ਨਕਦ": "cash", "ਸੁਪਰਵਾਈਜ਼ਰ": "supervisor", "ਨੂੰ": "ko",
    "ਸਾਡੇ": "sade", "ਡ੍ਰੈੱਸ": "dress", "ਸ਼ੂਜ਼": "shoes", "ਸੇਫਟੀ": "safety", "ਅਤੇ": "aur",
    # number words and the nouns of an agent's ask
    "ਇੱਕ": "ek", "ਦੋ": "do", "ਤਿੰਨ": "teen", "ਚਾਰ": "char", "ਪੰਜ": "paanch", "ਦਸ": "das", "ਲੱਖ": "lakh",
    "ਏਜੰਟ": "agent", "ਬਾਕੀ": "baaki", "ਵੀਜ਼ਾ": "visa", "ਗਾਹਕ": "customer",
}
OTHER_MORE = {
    # Tamil: payment apps, hand-over, per month, number words
    "கூகுள்": "google", "பே": "pe", "ஃபோன்": "phone", "அனுப்பி": "bhej", "அனுப்பவும்": "bhejo", "ஸ்கிரீன்ஷாட்": "screenshot",
    "மாதம்": "mahine", "ஆயிரம்": "hazaar", "ஆயிரத்து": "hazaar", "நூறு": "sau", "ஐநூறு": "paanch sau",
    "இரண்டாயிரம்": "do hazaar", "மூவாயிரம்": "teen hazaar", "ஐயாயிரம்": "paanch hazaar", "ரூபாய்": "rupaye",
    "ஒன்று": "ek", "இரண்டு": "do", "மூன்று": "teen", "நான்கு": "char", "ஐந்து": "paanch", "பத்து": "das",
    # Telugu
    "ఫోన్": "phone", "పే": "pe", "చేయండి": "karo", "నెలకు": "mahine", "వేలు": "hazaar", "వేల": "hazaar", "వెయ్యి": "hazaar",
    "వేయి": "hazaar", "వంద": "sau", "వందలు": "sau", "రెండు": "do", "మూడు": "teen", "నాలుగు": "char", "ఐదు": "paanch",
    "పది": "das", "ఒకటి": "ek", "రూపాయల": "rupaye",
    # Kannada
    "ಫೋನ್": "phone", "ಪೇ": "pe", "ಮಾಡಿ": "karo", "ತಿಂಗಳಿಗೆ": "mahine", "ತಿಂಗಳು": "mahine", "ಸಾವಿರ": "hazaar", "ನೂರು": "sau",
    "ಐನೂರು": "paanch sau", "ಎರಡು": "do", "ಮೂರು": "teen", "ನಾಲ್ಕು": "char", "ಐದು": "paanch", "ಹತ್ತು": "das", "ಒಂದು": "ek",
    # Malayalam
    "മാസം": "mahine", "ആയിരം": "hazaar", "നൂറ്": "sau", "അഞ്ഞൂറ്": "paanch sau", "രണ്ടായിരം": "do hazaar",
    "മൂവായിരം": "teen hazaar", "അയ്യായിരം": "paanch hazaar", "അക്കൗണ്ടിൽ": "account me", "നിക്ഷേപിക്കുക": "deposit karo",
    "ഏജന്റിന്റെ": "agent ka", "രണ്ട്": "do", "മൂന്ന്": "teen", "അഞ്ച്": "paanch", "പത്ത്": "das",
    # Bengali
    "ফোনপে": "phonepe", "পাঠিয়ে": "bhej", "দিন": "do", "মাসে": "mahine", "হাজার": "hazaar", "পনেরোশো": "pandrah sau",
    "পাঁচশো": "paanch sau", "দুইশো": "do sau", "তিনশো": "teen sau", "এক": "ek", "দুই": "do", "তিন": "teen", "পাঁচ": "paanch",
    "দশ": "das", "নম্বরে": "number pe", "পাঠান": "bhejo",
    # Gujarati
    "ગૂગલ": "google", "પે": "pe", "કરી": "kar", "દેજો": "dena", "મહિને": "mahine", "હજાર": "hazaar", "સો": "sau",
    "પાંચસો": "paanch sau", "બસો": "do sau", "ત્રણસો": "teen sau", "બે": "do", "ત્રણ": "teen", "પાંચ": "paanch", "દસ": "das",
    "એક": "ek", "એજન્ટને": "agent ko", "અઢી": "dhai",
    # Odia
    "ଫୋନପେ": "phonepe", "ପଠାନ୍ତୁ": "bhejo", "ମାସକୁ": "mahine", "ହଜାର": "hazaar", "ଶହ": "sau", "ପାଞ୍ଚଶହ": "paanch sau",
    "ପାଞ୍ଚ": "paanch", "ଦୁଇ": "do", "ତିନି": "teen", "ଦଶ": "das", "ଏକ": "ek", "ଟଙ୍କା": "rupaye", "ଗୁଗୁଲ": "google",
}


def _fold(text):
    """NFKC with the nukta dropped, so फ़ and फ are one letter."""
    return unicodedata.normalize("NFKC", text).replace("़", "").replace("਼", "")


WORDS = {}
for _table in (HINDI, PUNJABI, OTHER, HINDI_MORE, PUNJABI_MORE, OTHER_MORE):
    for _key, _value in _table.items():
        WORDS[_fold(_key)] = _value

# Letters from other alphabets that look Latin.
CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ѕ": "s", "ј": "j",
    "ԁ": "d", "ɡ": "g", "ո": "n", "ս": "u", "ν": "v", "ο": "o", "α": "a", "ε": "e", "ι": "i", "ρ": "p",
    "τ": "t", "κ": "k", "ı": "i", "ɑ": "a", "ᴀ": "a", "ʀ": "r", "ɢ": "g", "ᴇ": "e", "ɪ": "i", "ᴏ": "o",
    "ꜱ": "s", "ᴛ": "t", "ɴ": "n", "ᴜ": "u", "ʟ": "l", "ᴍ": "m", "ᴅ": "d", "ʏ": "y", "ᴋ": "k", "ᴘ": "p",
    "ᴄ": "c", "ʜ": "h", "ʙ": "b", "ᴡ": "w", "ᴢ": "z", "ᴠ": "v", "ʃ": "s",
})

# Present in text, drawn as nothing or as a blank. They split a word without changing how it reads.
INVISIBLE = {0x3164, 0x2800, 0x115F, 0x1160, 0xFFA0, 0x034F, 0x180E, 0x00AD, 0x200B, 0x200C, 0x200D, 0x2060,
             0xFEFF, 0x061C, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2066, 0x2067, 0x2068, 0x2069}


def invisible(char):
    code = ord(char)
    if code in INVISIBLE or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF or 0xE0000 <= code <= 0xE007F:
        return True
    if 0x0300 <= code <= 0x036F or 0x20D0 <= code <= 0x20FF:
        return True
    return unicodedata.category(char) == "Cf"


# Scripts the tables above do not read well: Bengali, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam.
THIN_SCRIPTS = ((0x0980, 0x09FF), (0x0A80, 0x0AFF), (0x0B00, 0x0B7F), (0x0B80, 0x0BFF), (0x0C00, 0x0C7F),
                (0x0C80, 0x0CFF), (0x0D00, 0x0D7F))
INDIC = ((0x0900, 0x097F),) + THIN_SCRIPTS + ((0x0A00, 0x0A7F),)
DIGIT_BASES = (0x0966, 0x09E6, 0x0A66, 0x0AE6, 0x0B66, 0x0BE6, 0x0C66, 0x0CE6, 0x0D66)


def in_ranges(char, ranges):
    code = ord(char)
    return any(low <= code <= high for low, high in ranges)
