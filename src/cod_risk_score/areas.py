"""Place names used to tell whether an address names a district, thana or area.

English spellings include the common older forms (Chittagong, Comilla, Bogra, Jessore,
Barisal). Bangla names cover all 64 districts and the busiest delivery areas.
"""

from __future__ import annotations

DISTRICTS_EN: tuple[str, ...] = (
    # Dhaka division
    "dhaka", "faridpur", "gazipur", "gopalganj", "kishoreganj", "kishorganj", "madaripur",
    "manikganj", "munshiganj", "narayanganj", "narsingdi", "rajbari", "shariatpur", "tangail",
    # Chattogram division
    "bandarban", "brahmanbaria", "chandpur", "chattogram", "chittagong", "cox's bazar",
    "coxs bazar", "cox bazar", "coxsbazar", "cumilla", "comilla", "feni", "khagrachhari",
    "khagrachari", "lakshmipur", "laxmipur", "noakhali", "rangamati",
    # Rajshahi division
    "bogura", "bogra", "joypurhat", "naogaon", "natore", "chapai nawabganj", "chapainawabganj",
    "pabna", "rajshahi", "sirajganj",
    # Khulna division
    "bagerhat", "chuadanga", "jashore", "jessore", "jhenaidah", "khulna", "kushtia", "magura",
    "meherpur", "narail", "satkhira",
    # Barishal division
    "barguna", "barishal", "barisal", "bhola", "jhalokati", "jhalakathi", "patuakhali",
    "pirojpur",
    # Sylhet division
    "habiganj", "moulvibazar", "maulvibazar", "sunamganj", "sylhet",
    # Rangpur division
    "dinajpur", "gaibandha", "kurigram", "lalmonirhat", "nilphamari", "panchagarh", "rangpur",
    "thakurgaon",
    # Mymensingh division
    "jamalpur", "mymensingh", "netrokona", "netrakona", "sherpur",
)  # fmt: skip

DISTRICTS_BN: tuple[str, ...] = (
    "ঢাকা", "ফরিদপুর", "গাজীপুর", "গোপালগঞ্জ", "কিশোরগঞ্জ", "মাদারীপুর", "মানিকগঞ্জ",
    "মুন্সিগঞ্জ", "নারায়ণগঞ্জ", "নরসিংদী", "রাজবাড়ী", "শরীয়তপুর", "টাঙ্গাইল",
    "বান্দরবান", "ব্রাহ্মণবাড়িয়া", "চাঁদপুর", "চট্টগ্রাম", "কক্সবাজার", "কুমিল্লা", "ফেনী",
    "খাগড়াছড়ি", "লক্ষ্মীপুর", "নোয়াখালী", "রাঙ্গামাটি",
    "বগুড়া", "জয়পুরহাট", "নওগাঁ", "নাটোর", "চাঁপাইনবাবগঞ্জ", "পাবনা", "রাজশাহী", "সিরাজগঞ্জ",
    "বাগেরহাট", "চুয়াডাঙ্গা", "যশোর", "ঝিনাইদহ", "খুলনা", "কুষ্টিয়া", "মাগুরা", "মেহেরপুর",
    "নড়াইল", "সাতক্ষীরা",
    "বরগুনা", "বরিশাল", "ভোলা", "ঝালকাঠি", "পটুয়াখালী", "পিরোজপুর",
    "হবিগঞ্জ", "মৌলভীবাজার", "সুনামগঞ্জ", "সিলেট",
    "দিনাজপুর", "গাইবান্ধা", "কুড়িগ্রাম", "লালমনিরহাট", "নীলফামারী", "পঞ্চগড়", "রংপুর",
    "ঠাকুরগাঁও",
    "জামালপুর", "ময়মনসিংহ", "নেত্রকোনা", "শেরপুর",
)  # fmt: skip

AREAS_EN: tuple[str, ...] = (
    # Dhaka city and around
    "mirpur", "dhanmondi", "uttara", "gulshan", "banani", "baridhara", "mohammadpur", "badda",
    "rampura", "khilgaon", "motijheel", "paltan", "shahbagh", "tejgaon", "farmgate", "mohakhali",
    "banasree", "banashree", "bashundhara", "jatrabari", "demra", "keraniganj", "savar",
    "ashulia", "tongi", "wari", "lalbagh", "kotwali", "sutrapur", "shyampur", "kamrangirchar",
    "hazaribagh", "kalabagan", "new market", "ramna", "shantinagar", "malibagh", "moghbazar",
    "kafrul", "pallabi", "cantonment", "khilkhet", "dakshinkhan", "uttarkhan", "turag",
    "vatara", "bhatara", "shah ali", "rupnagar", "adabor", "shyamoli", "agargaon",
    "sher-e-bangla nagar", "kawran bazar", "karwan bazar", "gendaria", "mugda", "sabujbag",
    "kadamtali", "azimpur", "lalmatia", "basabo", "goran", "aftabnagar", "nikunja", "kuril",
    "purbachal", "dhamrai", "dohar", "nawabganj", "kamalapur", "segunbagicha",
    "eskaton", "kakrail", "bijoy nagar", "mohanagar", "beraid", "dakkhinkhan", "bawnia",
    # Chattogram city and around
    "agrabad", "halishahar", "pahartali", "panchlaish", "khulshi", "bayezid", "chandgaon",
    "double mooring", "patenga", "bakalia", "chawkbazar", "gec", "nasirabad", "muradpur",
    "oxygen", "hathazari", "patiya", "sitakunda", "epz", "karnaphuli", "anwara", "raozan",
    "rangunia", "boalkhali", "fatikchhari", "mirsharai", "sandwip", "banshkhali",
    # Other busy towns
    "narayanganj sadar", "fatullah", "siddhirganj", "sonargaon", "rupganj", "kaliakair",
    "sreepur", "kapasia", "bhaluka", "trishal", "chowmuhani", "begumganj", "laksam",
    "daudkandi", "sreemangal", "beanibazar", "golapganj", "saidpur", "ishwardi", "shibganj",
)  # fmt: skip

AREAS_BN: tuple[str, ...] = (
    "মিরপুর", "ধানমন্ডি", "উত্তরা", "গুলশান", "বনানী", "মোহাম্মদপুর", "বাড্ডা", "রামপুরা",
    "খিলগাঁও", "মতিঝিল", "পল্টন", "তেজগাঁও", "ফার্মগেট", "মহাখালী", "বনশ্রী", "বসুন্ধরা",
    "যাত্রাবাড়ী", "ডেমরা", "কেরানীগঞ্জ", "সাভার", "আশুলিয়া", "টঙ্গী", "ওয়ারী", "লালবাগ",
    "শ্যামলী", "আদাবর", "মালিবাগ", "মগবাজার", "শান্তিনগর", "বাসাবো", "আজিমপুর", "কাফরুল",
    "পল্লবী", "খিলক্ষেত", "আগ্রাবাদ", "হালিশহর", "পাহাড়তলী", "পাঁচলাইশ", "খুলশী", "বায়েজিদ",
    "চান্দগাঁও", "পতেঙ্গা", "বাকলিয়া", "হাটহাজারী", "পটিয়া", "সীতাকুণ্ড", "ফতুল্লা",
    "সিদ্ধিরগঞ্জ", "সোনারগাঁও", "শ্রীমঙ্গল", "সৈয়দপুর",
)  # fmt: skip

# Words that show the address names an administrative unit even if the name is unknown.
ADMIN_MARKERS_EN = ("thana", "upazila", "upozila", "sadar", "p.s.", "ps:", "district", "zilla")
ADMIN_MARKERS_BN = ("থানা", "উপজেলা", "সদর", "জেলা")

# Words that show street-level detail.
DETAIL_MARKERS_EN = (
    "house", "road", "rd", "flat", "holding", "village", "vill", "gram", "block", "sector",
    "lane", "avenue", "para", "bari", "building", "tower", "floor", "market", "mosque",
    "school", "bazar", "more",
)  # fmt: skip
DETAIL_MARKERS_BN = ("বাসা", "বাড়ি", "রোড", "গ্রাম", "ব্লক", "সেক্টর", "লেন", "ফ্ল্যাট", "তলা", "মোড়", "বাজার")
