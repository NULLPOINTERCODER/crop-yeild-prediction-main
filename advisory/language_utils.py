"""Utilities for mapping Indian states/UTs to regional languages."""

LANGUAGE_INFO = {
    'en': {'code': 'en', 'name': 'English', 'native_name': 'English'},
    'hi': {'code': 'hi', 'name': 'Hindi', 'native_name': 'हिन्दी'},
    'or': {'code': 'or', 'name': 'Odia', 'native_name': 'ଓଡ଼ିଆ'},
    'gu': {'code': 'gu', 'name': 'Gujarati', 'native_name': 'ગુજરાતી'},
    'mr': {'code': 'mr', 'name': 'Marathi', 'native_name': 'मराठी'},
    'bn': {'code': 'bn', 'name': 'Bengali', 'native_name': 'বাংলা'},
    'pa': {'code': 'pa', 'name': 'Punjabi', 'native_name': 'ਪੰਜਾਬੀ'},
    'ta': {'code': 'ta', 'name': 'Tamil', 'native_name': 'தமிழ்'},
    'te': {'code': 'te', 'name': 'Telugu', 'native_name': 'తెలుగు'},
    'kn': {'code': 'kn', 'name': 'Kannada', 'native_name': 'ಕನ್ನಡ'},
    'ml': {'code': 'ml', 'name': 'Malayalam', 'native_name': 'മലയാളം'},
    'as': {'code': 'as', 'name': 'Assamese', 'native_name': 'অসমীয়া'},
    'ur': {'code': 'ur', 'name': 'Urdu', 'native_name': 'اردو'},
}

STATE_TO_LANGUAGE = {
    # Hindi-belt & northern Hindi-speaking states/UTs
    'uttar pradesh': 'hi',
    'bihar': 'hi',
    'madhya pradesh': 'hi',
    'rajasthan': 'hi',
    'haryana': 'hi',
    'delhi': 'hi',
    'nct of delhi': 'hi',
    'new delhi': 'hi',
    'uttarakhand': 'hi',
    'uttaranchal': 'hi',
    'jharkhand': 'hi',
    'chhattisgarh': 'hi',
    'himachal pradesh': 'hi',
    'chandigarh': 'hi',
    'andaman and nicobar islands': 'hi',
    # Regional language states/UTs
    'odisha': 'or',
    'orissa': 'or',
    'gujarat': 'gu',
    'dadra and nagar haveli and daman and diu': 'gu',
    'dadra and nagar haveli': 'gu',
    'daman and diu': 'gu',
    'maharashtra': 'mr',
    'goa': 'mr',
    'west bengal': 'bn',
    'tripura': 'bn',
    'punjab': 'pa',
    'tamil nadu': 'ta',
    'puducherry': 'ta',
    'pondicherry': 'ta',
    'andhra pradesh': 'te',
    'telangana': 'te',
    'karnataka': 'kn',
    'kerala': 'ml',
    'lakshadweep': 'ml',
    'assam': 'as',
    'jammu and kashmir': 'ur',
    'ladakh': 'hi',
    'sikkim': 'en',
    'manipur': 'en',
    'meghalaya': 'en',
    'mizoram': 'en',
    'nagaland': 'en',
    'arunachal pradesh': 'en',
}


def detect_language_from_state(state_name):
    """Return language metadata dict for an Indian state/UT name."""
    normalized = ' '.join((state_name or '').strip().lower().replace('&', 'and').split())
    if not normalized:
        return LANGUAGE_INFO['en']

    if normalized in STATE_TO_LANGUAGE:
        return LANGUAGE_INFO[STATE_TO_LANGUAGE[normalized]]

    for key, lang_code in STATE_TO_LANGUAGE.items():
        if key in normalized or normalized in key:
            return LANGUAGE_INFO[lang_code]

    return LANGUAGE_INFO['en']


def get_language_info(lang_code):
    """Return language metadata dict for a supported code, defaulting to English."""
    return LANGUAGE_INFO.get((lang_code or 'en').strip().lower(), LANGUAGE_INFO['en'])
