"""Seed data and reference tables for the Routset prototype.

Prices are a realistic demo snapshot for 14 Dec 2026. They are structured the
same way as Agmarknet daily arrivals data so the provider can be swapped for a
live data.gov.in feed without touching the advisor.
"""

PRICE_DATE = "2026-12-14"
PRICE_DATE_LABEL = "14 Dec 2026"
DATA_SOURCE = "Demo snapshot modelled on Agmarknet daily mandi prices"

CROPS = {
    "tomato": {
        "en": "Tomato",
        "hi": "टमाटर",
        "mr": "टोमॅटो",
        "spoilage_base_pct": 3.0,
        "spoilage_per_hour_pct": 0.8,
        "spoilage_cap_pct": 14.0,
        "color": "#D9483B",
    },
    "onion": {
        "en": "Onion",
        "hi": "प्याज",
        "mr": "कांदा",
        "spoilage_base_pct": 2.0,
        "spoilage_per_hour_pct": 0.35,
        "spoilage_cap_pct": 9.0,
        "color": "#7A4E8C",
    },
    "potato": {
        "en": "Potato",
        "hi": "आलू",
        "mr": "बटाटा",
        "spoilage_base_pct": 1.5,
        "spoilage_per_hour_pct": 0.25,
        "spoilage_cap_pct": 7.0,
        "color": "#B98536",
    },
}

CROP_ALIASES = {
    "tomato": [
        "tomato", "tomatoes", "tamatar", "tamaatar", "tamater",
        "टमाटर", "टोमॅटो", "टोमेटो", "तमाटर",
    ],
    "onion": [
        "onion", "onions", "pyaz", "pyaaz", "kanda", "kandha",
        "प्याज", "कांदा", "कांदे", "प्याज़",
    ],
    "potato": [
        "potato", "potatoes", "aloo", "alu", "batata", "bataka",
        "आलू", "बटाटा", "बटाटे", "आळू",
    ],
}

# Road distance is approximated from straight-line distance. These constants are
# deliberately visible in the UI assumptions rather than hidden in code.
ROAD_FACTOR = 1.28
AVERAGE_SPEED_KMH = 38.0

DEFAULT_TRANSPORT_RATE = 1.5
MAX_QUINTALS = 10000.0

MANDIS = [
    {
        "id": "pune",
        "name": "Pune APMC Market Yard (Gultekdi)",
        "name_hi": "पुणे कृषि उत्पन्न बाजार समिति (गुलटेकडी)",
        "name_mr": "पुणे कृषी उत्पन्न बाजार समिती (गुलटेकडी)",
        "district": "Pune",
        "district_hi": "पुणे",
        "district_mr": "पुणे",
        "lat": 18.4950,
        "lon": 73.8790,
        "commission_rate": 0.012,
        "flat_charge_per_q": 25.0,
    },
    {
        "id": "vashi",
        "name": "Vashi APMC Market",
        "name_hi": "वाशी एपीएमसी बाजार",
        "name_mr": "वाशी एपीएमसी बाजार",
        "district": "Navi Mumbai",
        "district_hi": "नवी मुंबई",
        "district_mr": "नवी मुंबई",
        "lat": 19.0771,
        "lon": 72.9987,
        "commission_rate": 0.015,
        "flat_charge_per_q": 30.0,
    },
    {
        "id": "nashik",
        "name": "Nashik APMC (Peth Road)",
        "name_hi": "नाशिक कृषि उत्पन्न बाजार समिति",
        "name_mr": "नाशिक कृषी उत्पन्न बाजार समिती",
        "district": "Nashik",
        "district_hi": "नाशिक",
        "district_mr": "नाशिक",
        "lat": 19.9975,
        "lon": 73.7898,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "lasalgaon",
        "name": "Lasalgaon APMC",
        "name_hi": "लासलगाव कृषि उत्पन्न बाजार समिति",
        "name_mr": "लासलगाव कृषी उत्पन्न बाजार समिती",
        "district": "Nashik",
        "district_hi": "नाशिक",
        "district_mr": "नाशिक",
        "lat": 20.1490,
        "lon": 74.2300,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "pimpalgaon",
        "name": "Pimpalgaon APMC",
        "name_hi": "पिंपळगांव कृषि उत्पन्न बाजार समिति",
        "name_mr": "पिंपळगाव कृषी उत्पन्न बाजार समिती",
        "district": "Nashik",
        "district_hi": "नाशिक",
        "district_mr": "नाशिक",
        "lat": 20.1700,
        "lon": 73.9900,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "nagpur",
        "name": "Nagpur APMC (Kalamna)",
        "name_hi": "नागपुर कृषि उत्पन्न बाजार समिति (कळमना)",
        "name_mr": "नागपूर कृषी उत्पन्न बाजार समिती (कळमना)",
        "district": "Nagpur",
        "district_hi": "नागपुर",
        "district_mr": "नागपूर",
        "lat": 21.1660,
        "lon": 79.1080,
        "commission_rate": 0.012,
        "flat_charge_per_q": 25.0,
    },
    {
        "id": "aurangabad",
        "name": "Chhatrapati Sambhajinagar APMC",
        "name_hi": "छत्रपति संभाजीनगर कृषि उत्पन्न बाजार समिति",
        "name_mr": "छत्रपती संभाजीनगर कृषी उत्पन्न बाजार समिती",
        "district": "Chhatrapati Sambhajinagar",
        "district_hi": "छत्रपति संभाजीनगर",
        "district_mr": "छत्रपती संभाजीनगर",
        "lat": 19.8762,
        "lon": 75.3433,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "solapur",
        "name": "Solapur APMC",
        "name_hi": "सोलापुर कृषि उत्पन्न बाजार समिति",
        "name_mr": "सोलापूर कृषी उत्पन्न बाजार समिती",
        "district": "Solapur",
        "district_hi": "सोलापुर",
        "district_mr": "सोलापूर",
        "lat": 17.6599,
        "lon": 75.9064,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "kolhapur",
        "name": "Kolhapur APMC",
        "name_hi": "कोल्हापुर कृषि उत्पन्न बाजार समिति",
        "name_mr": "कोल्हापूर कृषी उत्पन्न बाजार समिती",
        "district": "Kolhapur",
        "district_hi": "कोल्हापुर",
        "district_mr": "कोल्हापूर",
        "lat": 16.7050,
        "lon": 74.2433,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "sangli",
        "name": "Sangli APMC",
        "name_hi": "सांगली कृषि उत्पन्न बाजार समिति",
        "name_mr": "सांगली कृषी उत्पन्न बाजार समिती",
        "district": "Sangli",
        "district_hi": "सांगली",
        "district_mr": "सांगली",
        "lat": 16.8524,
        "lon": 74.5815,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "ahmednagar",
        "name": "Ahmednagar APMC",
        "name_hi": "अहमदनगर कृषि उत्पन्न बाजार समिति",
        "name_mr": "अहमदनगर कृषी उत्पन्न बाजार समिती",
        "district": "Ahmednagar",
        "district_hi": "अहमदनगर",
        "district_mr": "अहमदनगर",
        "lat": 19.0948,
        "lon": 74.7480,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "jalgaon",
        "name": "Jalgaon APMC",
        "name_hi": "जलगांव कृषि उत्पन्न बाजार समिति",
        "name_mr": "जळगाव कृषी उत्पन्न बाजार समिती",
        "district": "Jalgaon",
        "district_hi": "जलगांव",
        "district_mr": "जळगाव",
        "lat": 21.0077,
        "lon": 75.5626,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "latur",
        "name": "Latur APMC",
        "name_hi": "लातूर कृषि उत्पन्न बाजार समिति",
        "name_mr": "लातूर कृषी उत्पन्न बाजार समिती",
        "district": "Latur",
        "district_hi": "लातूर",
        "district_mr": "लातूर",
        "lat": 18.4088,
        "lon": 76.5604,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "amravati",
        "name": "Amravati APMC",
        "name_hi": "अमरावती कृषि उत्पन्न बाजार समिति",
        "name_mr": "अमरावती कृषी उत्पन्न बाजार समिती",
        "district": "Amravati",
        "district_hi": "अमरावती",
        "district_mr": "अमरावती",
        "lat": 20.9320,
        "lon": 77.7523,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
    {
        "id": "chandrapur",
        "name": "Chandrapur APMC",
        "name_hi": "चंद्रपुर कृषि उत्पन्न बाजार समिति",
        "name_mr": "चंद्रपूर कृषी उत्पन्न बाजार समिती",
        "district": "Chandrapur",
        "district_hi": "चंद्रपुर",
        "district_mr": "चंद्रपूर",
        "lat": 19.9615,
        "lon": 79.2961,
        "commission_rate": 0.010,
        "flat_charge_per_q": 20.0,
    },
]

# Modal price in rupees per quintal for each crop at each mandi.
PRICES = {
    "tomato": {
        "pune": 1480, "vashi": 1720, "nashik": 1180, "lasalgaon": 1120,
        "pimpalgaon": 1100, "nagpur": 1850, "aurangabad": 1350,
        "solapur": 1280, "kolhapur": 1320, "sangli": 1240,
        "ahmednagar": 1150, "jalgaon": 1020, "latur": 1180,
        "amravati": 1340, "chandrapur": 1520,
    },
    "onion": {
        "pune": 2350, "vashi": 2700, "nashik": 2150, "lasalgaon": 2280,
        "pimpalgaon": 2250, "nagpur": 2500, "aurangabad": 2200,
        "solapur": 1950, "kolhapur": 1850, "sangli": 1900,
        "ahmednagar": 2050, "jalgaon": 1750, "latur": 1800,
        "amravati": 2100, "chandrapur": 2300,
    },
    "potato": {
        "pune": 1320, "vashi": 1550, "nashik": 1180, "lasalgaon": 1050,
        "pimpalgaon": 1020, "nagpur": 1480, "aurangabad": 1220,
        "solapur": 1120, "kolhapur": 1400, "sangli": 1180,
        "ahmednagar": 1080, "jalgaon": 1000, "latur": 1100,
        "amravati": 1200, "chandrapur": 1300,
    },
}

# Price band around the modal price used to show min-max on each card.
PRICE_BAND = {
    "tomato": (0.84, 1.18),
    "onion": (0.86, 1.16),
    "potato": (0.88, 1.14),
}

VILLAGES = [
    {"id": "pune", "name": "Pune", "name_hi": "पुणे", "name_mr": "पुणे", "district": "Pune", "lat": 18.5204, "lon": 73.8567, "aliases": ["poona", "पुणे"]},
    {"id": "shirur", "name": "Shirur", "name_hi": "शिरूर", "name_mr": "शिरूर", "district": "Pune", "lat": 18.7116, "lon": 74.3778, "aliases": ["shiroor", "शिरूर"]},
    {"id": "junnar", "name": "Junnar", "name_hi": "जुन्नर", "name_mr": "जुन्नर", "district": "Pune", "lat": 19.2080, "lon": 73.8790, "aliases": ["junar", "जुन्नर"]},
    {"id": "baramati", "name": "Baramati", "name_hi": "बारामती", "name_mr": "बारामती", "district": "Pune", "lat": 18.1517, "lon": 74.5767, "aliases": ["बारामती"]},
    {"id": "indapur", "name": "Indapur", "name_hi": "इंदापूर", "name_mr": "इंदापूर", "district": "Pune", "lat": 18.1180, "lon": 75.0260, "aliases": ["indapur", "इंदापूर"]},
    {"id": "daund", "name": "Daund", "name_hi": "दौंड", "name_mr": "दौंड", "district": "Pune", "lat": 18.4650, "lon": 74.5830, "aliases": ["dound", "दौंड"]},
    {"id": "talegaon", "name": "Talegaon Dabhade", "name_hi": "तळेगांव दाभाडे", "name_mr": "तळेगाव दाभाडे", "district": "Pune", "lat": 18.7370, "lon": 73.6750, "aliases": ["talegaon", "तळेगाव", "तळेगांव"]},
    {"id": "chakan", "name": "Chakan", "name_hi": "चाकण", "name_mr": "चाकण", "district": "Pune", "lat": 18.7600, "lon": 73.8600, "aliases": ["chakan", "चाकण"]},
    {"id": "nashik", "name": "Nashik", "name_hi": "नाशिक", "name_mr": "नाशिक", "district": "Nashik", "lat": 19.9975, "lon": 73.7898, "aliases": ["nasik", "नाशिक"]},
    {"id": "lasalgaon", "name": "Lasalgaon", "name_hi": "लासलगाव", "name_mr": "लासलगाव", "district": "Nashik", "lat": 20.1490, "lon": 74.2300, "aliases": ["लासलगाव"]},
    {"id": "pimpalgaon", "name": "Pimpalgaon Baswant", "name_hi": "पिंपळगांव बसवंत", "name_mr": "पिंपळगाव बसवंत", "district": "Nashik", "lat": 20.1700, "lon": 73.9900, "aliases": ["pimpalgaon", "पिंपळगाव", "पिंपळगांव"]},
    {"id": "malegaon", "name": "Malegaon", "name_hi": "मालेगांव", "name_mr": "मालेगाव", "district": "Nashik", "lat": 20.5579, "lon": 74.5282, "aliases": ["मालेगाव", "मालेगांव"]},
    {"id": "ahmednagar", "name": "Ahmednagar", "name_hi": "अहमदनगर", "name_mr": "अहमदनगर", "district": "Ahmednagar", "lat": 19.0948, "lon": 74.7480, "aliases": ["nagar", "अहमदनगर", "नगर"]},
    {"id": "rahuri", "name": "Rahuri", "name_hi": "राहुरी", "name_mr": "राहुरी", "district": "Ahmednagar", "lat": 19.3900, "lon": 74.6500, "aliases": ["राहुरी"]},
    {"id": "shirdi", "name": "Shirdi", "name_hi": "शिर्डी", "name_mr": "शिर्डी", "district": "Ahmednagar", "lat": 19.7660, "lon": 74.4770, "aliases": ["शिर्डी"]},
    {"id": "aurangabad", "name": "Chhatrapati Sambhajinagar", "name_hi": "छत्रपति संभाजीनगर", "name_mr": "छत्रपती संभाजीनगर", "district": "Chhatrapati Sambhajinagar", "lat": 19.8762, "lon": 75.3433, "aliases": ["aurangabad", "sambhajinagar", "औरंगाबाद", "संभाजीनगर"]},
    {"id": "jalna", "name": "Jalna", "name_hi": "जालना", "name_mr": "जालना", "district": "Jalna", "lat": 19.8347, "lon": 75.8816, "aliases": ["जालना"]},
    {"id": "nagpur", "name": "Nagpur", "name_hi": "नागपुर", "name_mr": "नागपूर", "district": "Nagpur", "lat": 21.1458, "lon": 79.0882, "aliases": ["नागपुर", "नागपूर"]},
    {"id": "amravati", "name": "Amravati", "name_hi": "अमरावती", "name_mr": "अमरावती", "district": "Amravati", "lat": 20.9320, "lon": 77.7523, "aliases": ["अमरावती"]},
    {"id": "chandrapur", "name": "Chandrapur", "name_hi": "चंद्रपुर", "name_mr": "चंद्रपूर", "district": "Chandrapur", "lat": 19.9615, "lon": 79.2961, "aliases": ["चंद्रपुर", "चंद्रपूर"]},
    {"id": "solapur", "name": "Solapur", "name_hi": "सोलापुर", "name_mr": "सोलापूर", "district": "Solapur", "lat": 17.6599, "lon": 75.9064, "aliases": ["sholapur", "सोलापूर", "सोलापुर"]},
    {"id": "kolhapur", "name": "Kolhapur", "name_hi": "कोल्हापुर", "name_mr": "कोल्हापूर", "district": "Kolhapur", "lat": 16.7050, "lon": 74.2433, "aliases": ["कोल्हापूर", "कोल्हापुर"]},
    {"id": "sangli", "name": "Sangli", "name_hi": "सांगली", "name_mr": "सांगली", "district": "Sangli", "lat": 16.8524, "lon": 74.5815, "aliases": ["सांगली"]},
    {"id": "miraj", "name": "Miraj", "name_hi": "मिरज", "name_mr": "मिरज", "district": "Sangli", "lat": 16.8300, "lon": 74.6400, "aliases": ["मिरज"]},
    {"id": "satara", "name": "Satara", "name_hi": "सतारा", "name_mr": "सातारा", "district": "Satara", "lat": 17.6805, "lon": 74.0183, "aliases": ["सतारा", "सातारा"]},
    {"id": "karad", "name": "Karad", "name_hi": "कराड", "name_mr": "कराड", "district": "Satara", "lat": 17.2890, "lon": 74.1810, "aliases": ["कराड"]},
    {"id": "wai", "name": "Wai", "name_hi": "वाई", "name_mr": "वाई", "district": "Satara", "lat": 17.9500, "lon": 73.8900, "aliases": ["वाई"]},
    {"id": "ichalkaranji", "name": "Ichalkaranji", "name_hi": "इचलकरंजी", "name_mr": "इचलकरंजी", "district": "Kolhapur", "lat": 16.6900, "lon": 74.4600, "aliases": ["इचलकरंजी"]},
    {"id": "jalgaon", "name": "Jalgaon", "name_hi": "जलगांव", "name_mr": "जळगाव", "district": "Jalgaon", "lat": 21.0077, "lon": 75.5626, "aliases": ["जळगाव", "जलगांव"]},
    {"id": "bhusawal", "name": "Bhusawal", "name_hi": "भुसावल", "name_mr": "भुसावळ", "district": "Jalgaon", "lat": 21.0450, "lon": 75.7670, "aliases": ["भुसावल", "भुसावळ"]},
    {"id": "dhule", "name": "Dhule", "name_hi": "धुले", "name_mr": "धुळे", "district": "Dhule", "lat": 20.9042, "lon": 74.7749, "aliases": ["धुळे", "धुले"]},
    {"id": "latur", "name": "Latur", "name_hi": "लातूर", "name_mr": "लातूर", "district": "Latur", "lat": 18.4088, "lon": 76.5604, "aliases": ["लातूर"]},
    {"id": "osmanabad", "name": "Osmanabad", "name_hi": "उस्मानाबाद", "name_mr": "उस्मानाबाद", "district": "Dharashiv", "lat": 18.1860, "lon": 76.0390, "aliases": ["dharashiv", "उस्मानाबाद", "धाराशिव"]},
    {"id": "beed", "name": "Beed", "name_hi": "बीड", "name_mr": "बीड", "district": "Beed", "lat": 18.9891, "lon": 75.7601, "aliases": ["bid", "बीड"]},
    {"id": "nanded", "name": "Nanded", "name_hi": "नांदेड", "name_mr": "नांदेड", "district": "Nanded", "lat": 19.1383, "lon": 77.3210, "aliases": ["नांदेड"]},
    {"id": "akola", "name": "Akola", "name_hi": "अकोला", "name_mr": "अकोला", "district": "Akola", "lat": 20.7000, "lon": 77.0000, "aliases": ["अकोला"]},
    {"id": "yavatmal", "name": "Yavatmal", "name_hi": "यवतमाल", "name_mr": "यवतमाळ", "district": "Yavatmal", "lat": 20.3880, "lon": 78.1200, "aliases": ["यवतमाल", "यवतमाळ"]},
    {"id": "wardha", "name": "Wardha", "name_hi": "वर्धा", "name_mr": "वर्धा", "district": "Wardha", "lat": 20.7453, "lon": 78.6022, "aliases": ["वर्धा"]},
    {"id": "kalyan", "name": "Kalyan", "name_hi": "कल्याण", "name_mr": "कल्याण", "district": "Thane", "lat": 19.2403, "lon": 73.1305, "aliases": ["कल्याण"]},
    {"id": "panvel", "name": "Panvel", "name_hi": "पनवेल", "name_mr": "पनवेल", "district": "Raigad", "lat": 18.9894, "lon": 73.1175, "aliases": ["पनवेल"]},
    {"id": "vashi", "name": "Vashi, Navi Mumbai", "name_hi": "वाशी, नवी मुंबई", "name_mr": "वाशी, नवी मुंबई", "district": "Navi Mumbai", "lat": 19.0771, "lon": 72.9987, "aliases": ["vashi", "navi mumbai", "वाशी", "नवी मुंबई"]},
    {"id": "alibaug", "name": "Alibaug", "name_hi": "अलिबाग", "name_mr": "अलिबाग", "district": "Raigad", "lat": 18.6414, "lon": 72.8722, "aliases": ["alibag", "अलिबाग"]},
    {"id": "ratnagiri", "name": "Ratnagiri", "name_hi": "रत्नागिरि", "name_mr": "रत्नागिरी", "district": "Ratnagiri", "lat": 16.9900, "lon": 73.3000, "aliases": ["रत्नागिरि", "रत्नागिरी"]},
    {"id": "ahemdnagar_rail", "name": "Puntamba", "name_hi": "पुणतांबा", "name_mr": "पुणतांबा", "district": "Ahmednagar", "lat": 19.7500, "lon": 74.6200, "aliases": ["puntamba", "पुणतांबा"]},
]

UNIT_ALIASES = {
    "quintal": ["quintal", "quintals", "qntl", "qtl", "q", "kwintal", "क्विंटल", "क्विंटल्स", "क्विं", "क्विंटलमध्ये"],
    "kg": ["kg", "kgs", "kilo", "kilos", "kilogram", "kilograms", "किलो", "किलोग्राम", "किलोग्रॅम", "किलोस"],
    "tonne": ["tonne", "tonnes", "ton", "tons", "टन", "टन्स"],
}

UNITS_TO_QUINTALS = {
    "quintal": 1.0,
    "kg": 0.01,
    "tonne": 10.0,
}

LANGUAGE_CODES = {
    "en": "en-IN",
    "hi": "hi-IN",
    "mr": "mr-IN",
}
