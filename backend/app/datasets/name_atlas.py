"""Name Atlas — Reproducible Six-Script Synthetic Name Matching Dataset.

Supports:
1. Latin
2. Devanagari
3. Tamil
4. Arabic
5. Cyrillic
6. Han (Chinese)

Governance & Provenance:
- Every pair in Name Atlas carries an explicit ``label_source`` field
  (``synthetic_assumed``). It does NOT fabricate verified real-world identity
  labels.
- ``origin_group`` metadata is strictly documented for **Fairness Auditing
  only** and must NEVER be used as a matching feature.
- Train, validation (calibration), and held-out test splits are partitioned
  strictly by ``entity_id`` cluster so zero person identities leak across
  splits.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.matching.six_script import detect_script_six

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data"

LABEL_SOURCE_TYPES = {
    "verified_public_data": "Verified public ground truth (none fabricated here)",
    "synthetic_assumed": "Synthetic assumed match/non-match pairs for research evaluation",
    "generated_assumptions": "Rule-generated adversarial/augmentation assumptions awaiting review",
    "human_reviewed_examples": "Synthetic or public examples validated by a human reviewer",
}


@dataclass(frozen=True)
class EntityProfile:
    entity_id: str
    origin_group: str
    canonical_latin: str
    given_latin: str
    family_latin: str
    scripts: dict[str, str]
    romanizations: tuple[str, ...]
    order_variants: tuple[str, ...]
    initial_variants: tuple[str, ...]
    missing_part_variants: tuple[str, ...]
    spelling_variants: tuple[str, ...]
    homoglyph_variants: tuple[str, ...]
    is_mononym: bool = False


# 50 curated synthetic entity clusters balanced across 5 documented naming-tradition
# audit groups (10 per group) and spanning all 6 scripts.
_ENTITY_PROFILES: list[EntityProfile] = [
    # --- South Asian (10 entities) ---
    EntityProfile(
        "ENT_SA_01", "south_asian", "Rahul Sharma", "Rahul", "Sharma",
        {"Latin": "Rahul Sharma", "Devanagari": "राहुल शर्मा", "Tamil": "ராகுல் சர்மா",
         "Arabic": "راهول شارما", "Cyrillic": "Рахул Шарма", "Han": "拉胡尔 夏尔马"},
        ("Rahula Sharma", "Rahul Sharmah"), ("Sharma Rahul", "Sharma, Rahul", "शर्मा राहुल"),
        ("R. Sharma", "R Sharma", "Sharma, R."), ("Rahul", "Rahul Kumar Sharma"),
        ("Rahool Sharma", "Rahul Shrma"), ("Rаhul Sharma", "Ｒａｈｕｌ Sharma"),
    ),
    EntityProfile(
        "ENT_SA_02", "south_asian", "Priya Nair", "Priya", "Nair",
        {"Latin": "Priya Nair", "Devanagari": "प्रिया नायर", "Tamil": "பிரியா நாயர்",
         "Arabic": "بريا ناير", "Cyrillic": "Прия Наир", "Han": "普里亚 奈尔"},
        ("Priya Nayar", "Priyaa Nair"), ("Nair Priya", "Nair, Priya"),
        ("P. Nair", "P Nair"), ("Priya", "Priya Devi Nair"),
        ("Prya Nair", "Priya Naer"), ("Prіya Nair", "Priyа Nair"),
    ),
    EntityProfile(
        "ENT_SA_03", "south_asian", "Amit Kumar", "Amit", "Kumar",
        {"Latin": "Amit Kumar", "Devanagari": "अमित कुमार", "Tamil": "அமித் குமார்",
         "Arabic": "أميت كومار", "Cyrillic": "Амит Кумар", "Han": "阿米特 库马尔"},
        ("Amith Kumar", "Amit Kumaar"), ("Kumar Amit", "कुमार अमित"),
        ("A. Kumar", "A Kumar"), ("Amit", "Amit Kumar Verma"),
        ("Amitt Kumar", "Amit Kumr"), ("Аmit Kumar", "Amit Кumar"),
    ),
    EntityProfile(
        "ENT_SA_04", "south_asian", "Deepak Joshi", "Deepak", "Joshi",
        {"Latin": "Deepak Joshi", "Devanagari": "दीपक जोशी", "Tamil": "தீபக் ஜோஷி",
         "Arabic": "ديباك جوشي", "Cyrillic": "Дипак Джоши", "Han": "迪帕克 乔希"},
        ("Dipak Joshi", "Deepak Joshee"), ("Joshi Deepak", "Joshi, Deepak"),
        ("D. Joshi", "D Joshi"), ("Deepak", "Deepak Prasad Joshi"),
        ("Deepack Joshi", "Dipak Joshy"), ("Deеpak Joshi", "Deepak Jоshi"),
    ),
    EntityProfile(
        "ENT_SA_05", "south_asian", "Kavita Menon", "Kavita", "Menon",
        {"Latin": "Kavita Menon", "Devanagari": "कविता मेनन", "Tamil": "கவிதா மேனன்",
         "Arabic": "كافيتا مينون", "Cyrillic": "Кавита Менон", "Han": "卡维塔 梅农"},
        ("Kavitha Menon", "Kawita Menon"), ("Menon Kavita", "Menon, Kavita"),
        ("K. Menon", "K Menon"), ("Kavita", "Kavita Lakshmi Menon"),
        ("Kaveeta Menon", "Kavita Mennon"), ("Kаvita Menon", "Kavita Меnon"),
    ),
    EntityProfile(
        "ENT_SA_06", "south_asian", "Suresh Krishnan", "Suresh", "Krishnan",
        {"Latin": "Suresh Krishnan", "Devanagari": "सुरेश कृष्णन", "Tamil": "சுரேஷ் கிருஷ்ணன்",
         "Arabic": "سوريش كريشنان", "Cyrillic": "Суреш Кришнан", "Han": "苏雷什 克里希南"},
        ("Suresha Krishnan", "Suresh Krishnam"), ("Krishnan Suresh", "Krishnan, Suresh"),
        ("S. Krishnan", "S Krishnan"), ("Suresh", "Suresh Babu Krishnan"),
        ("Sures Krishnan", "Suresh Krishan"), ("Surеsh Krishnan", "Suresh Кrishnan"),
    ),
    EntityProfile(
        "ENT_SA_07", "south_asian", "Anjali Kulkarni", "Anjali", "Kulkarni",
        {"Latin": "Anjali Kulkarni", "Devanagari": "अंजली कुलकर्णी", "Tamil": "அஞ்சலி குல்கர்னி",
         "Arabic": "أنجالي كولكارني", "Cyrillic": "Анджали Кулкарни", "Han": "安贾莉 库尔卡尼"},
        ("Anjalee Kulkarni", "Anjali Kulkurni"), ("Kulkarni Anjali", "Kulkarni, Anjali"),
        ("A. Kulkarni", "A Kulkarni"), ("Anjali", "Anjali Deshpande Kulkarni"),
        ("Anjaly Kulkarni", "Anjali Kulkarnii"), ("Аnjali Kulkarni", "Anjali Кulkarni"),
    ),
    EntityProfile(
        "ENT_SA_08", "south_asian", "Arjun", "Arjun", "",
        {"Latin": "Arjun", "Devanagari": "अर्जुन", "Tamil": "அர்ஜுன்",
         "Arabic": "أرجون", "Cyrillic": "Арджун", "Han": "阿尔俊"},
        ("Arjuna", "Arjoon"), ("Arjun",), ("A.",), ("Arjun",),
        ("Arjunn", "Arjunh"), ("Аrjun", "Arjuп"), is_mononym=True,
    ),
    EntityProfile(
        "ENT_SA_09", "south_asian", "Meena Iyer", "Meena", "Iyer",
        {"Latin": "Meena Iyer", "Devanagari": "मीना अय्यर", "Tamil": "மீனா ஐயர்",
         "Arabic": "مينا أيير", "Cyrillic": "Мина Айер", "Han": "米娜 艾耶尔"},
        ("Mina Iyer", "Meena Ayyar"), ("Iyer Meena", "Iyer, Meena"),
        ("M. Iyer", "M Iyer"), ("Meena", "Meena Sundaram Iyer"),
        ("Meenaa Iyer", "Mina Iyar"), ("Meеna Iyer", "Meena Іyer"),
    ),
    EntityProfile(
        "ENT_SA_10", "south_asian", "Vikram Desai", "Vikram", "Desai",
        {"Latin": "Vikram Desai", "Devanagari": "विक्रम देसाई", "Tamil": "விக்ரம் தேசாய்",
         "Arabic": "فيكرام ديساي", "Cyrillic": "Викрам Десаи", "Han": "维克拉姆 德赛"},
        ("Wickram Desai", "Vikrama Desai"), ("Desai Vikram", "Desai, Vikram"),
        ("V. Desai", "V Desai"), ("Vikram", "Vikram Singh Desai"),
        ("Vikrm Desai", "Vikram Desay"), ("Vikrаm Desai", "Vikram Dеsai"),
    ),
    # --- Arabic / Middle Eastern (10 entities) ---
    EntityProfile(
        "ENT_AR_01", "arabic_middle_eastern", "Muhammad Ali", "Muhammad", "Ali",
        {"Latin": "Muhammad Ali", "Arabic": "محمد علي", "Devanagari": "मुहम्मद अली",
         "Tamil": "முகம்மது அலி", "Cyrillic": "Мухаммад Али", "Han": "穆罕默德 阿里"},
        ("Mohamed Ali", "Mohammed Ali", "Muhammed Ali"), ("Ali Muhammad", "Ali, Muhammad"),
        ("M. Ali", "M Ali"), ("Muhammad", "Muhammad Hasan Ali"),
        ("Mohamed Aly", "Mohamad Ali"), ("Muhammаd Ali", "Muhammad Аli"),
    ),
    EntityProfile(
        "ENT_AR_02", "arabic_middle_eastern", "Omar Hassan", "Omar", "Hassan",
        {"Latin": "Omar Hassan", "Arabic": "عمر حسن", "Devanagari": "उमर हसन",
         "Tamil": "உமர் ஹசன்", "Cyrillic": "Омар Хасан", "Han": "奥马尔 哈桑"},
        ("Umar Hasan", "Omar Hasan"), ("Hassan Omar", "Hassan, Omar"),
        ("O. Hassan", "O Hassan"), ("Omar", "Omar Tariq Hassan"),
        ("Omarr Hassan", "Omar Hassaan"), ("Оmar Hassan", "Omar Hаssan"),
    ),
    EntityProfile(
        "ENT_AR_03", "arabic_middle_eastern", "Fatima Mansour", "Fatima", "Mansour",
        {"Latin": "Fatima Mansour", "Arabic": "فاطمة منصور", "Devanagari": "फातिमा मंसूर",
         "Tamil": "பாத்திமா மன்சூர்", "Cyrillic": "Фатима Мансур", "Han": "法蒂玛 曼苏尔"},
        ("Fatimah Mansur", "Fatma Mansour"), ("Mansour Fatima", "Mansour, Fatima"),
        ("F. Mansour", "F Mansour"), ("Fatima", "Fatima Zahra Mansour"),
        ("Fateema Mansour", "Fatima Mansoor"), ("Fаtima Mansour", "Fatima Маnsour"),
    ),
    EntityProfile(
        "ENT_AR_04", "arabic_middle_eastern", "Khalid Ibrahim", "Khalid", "Ibrahim",
        {"Latin": "Khalid Ibrahim", "Arabic": "خالد إبراهيم", "Devanagari": "खालिद इब्राहिम",
         "Tamil": "காலித் இப்ராஹிம்", "Cyrillic": "Халид Ибрагим", "Han": "哈立德 伊布拉欣"},
        ("Khaled Ibrahim", "Khalid Ebrahim"), ("Ibrahim Khalid", "Ibrahim, Khalid"),
        ("K. Ibrahim", "K Ibrahim"), ("Khalid", "Khalid Saleh Ibrahim"),
        ("Khaleed Ibrahim", "Khalid Ibraheem"), ("Khаlid Ibrahim", "Khalid Іbrahim"),
    ),
    EntityProfile(
        "ENT_AR_05", "arabic_middle_eastern", "Yusuf Karim", "Yusuf", "Karim",
        {"Latin": "Yusuf Karim", "Arabic": "يوسف كريم", "Devanagari": "यूसुफ करीम",
         "Tamil": "யூசுப் கரீம்", "Cyrillic": "Юсуф Карим", "Han": "优素福 卡里姆"},
        ("Youssef Kareem", "Yousuf Karim"), ("Karim Yusuf", "Karim, Yusuf"),
        ("Y. Karim", "Y Karim"), ("Yusuf", "Yusuf Nasser Karim"),
        ("Yusof Karim", "Yusuf Kariim"), ("Yusuf Kаrim", "Yusuf Кarim"),
    ),
    EntityProfile(
        "ENT_AR_06", "arabic_middle_eastern", "Layla Haddad", "Layla", "Haddad",
        {"Latin": "Layla Haddad", "Arabic": "ليلى حداد", "Devanagari": "लैला हद्दाद",
         "Tamil": "லைலா ஹதாத்", "Cyrillic": "Лейла Хаддад", "Han": "莱拉 哈达德"},
        ("Leila Haddad", "Laila Hadad"), ("Haddad Layla", "Haddad, Layla"),
        ("L. Haddad", "L Haddad"), ("Layla", "Layla Samir Haddad"),
        ("Laylaa Haddad", "Leila Haddaad"), ("Lаyla Haddad", "Layla Hаddad"),
    ),
    EntityProfile(
        "ENT_AR_07", "arabic_middle_eastern", "Tariq Al-Mansoor", "Tariq", "Al-Mansoor",
        {"Latin": "Tariq Al-Mansoor", "Arabic": "طارق المنصور", "Devanagari": "तारिक अल मंसूर",
         "Tamil": "தாரிக் அல் மன்சூர்", "Cyrillic": "Тарик Аль-Мансур", "Han": "塔里克 曼苏尔"},
        ("Tarek Al Mansur", "Tariq Almansoor"), ("Al-Mansoor Tariq", "Al-Mansoor, Tariq"),
        ("T. Al-Mansoor", "T Al Mansoor"), ("Tariq", "Tariq Zayd Al-Mansoor"),
        ("Tarikh Al-Mansoor", "Tarek El-Mansoor"), ("Tаriq Al-Mansoor", "Tariq Аl-Mansoor"),
    ),
    EntityProfile(
        "ENT_AR_08", "arabic_middle_eastern", "Ahmad", "Ahmad", "",
        {"Latin": "Ahmad", "Arabic": "أحمد", "Devanagari": "अहमद",
         "Tamil": "அஹ்மத்", "Cyrillic": "Ахмад", "Han": "艾哈迈德"},
        ("Ahmed", "Achmad"), ("Ahmad",), ("A.",), ("Ahmad",),
        ("Ahmaad", "Ahamad"), ("Аhmad", "Ahmаd"), is_mononym=True,
    ),
    EntityProfile(
        "ENT_AR_09", "arabic_middle_eastern", "Nadia Farouk", "Nadia", "Farouk",
        {"Latin": "Nadia Farouk", "Arabic": "نادية فاروق", "Devanagari": "नादिया फारूक",
         "Tamil": "நதியா பாரூக்", "Cyrillic": "Надия Фарук", "Han": "纳迪亚 法鲁克"},
        ("Nadiya Faruq", "Nadia Farooq"), ("Farouk Nadia", "Farouk, Nadia"),
        ("N. Farouk", "N Farouk"), ("Nadia", "Nadia Amin Farouk"),
        ("Nadya Farouk", "Nadia Farok"), ("Nаdia Farouk", "Nadia Fаrouk"),
    ),
    EntityProfile(
        "ENT_AR_10", "arabic_middle_eastern", "Samir Qureshi", "Samir", "Qureshi",
        {"Latin": "Samir Qureshi", "Arabic": "سمير قريشي", "Devanagari": "समीर कुरेशी",
         "Tamil": "சமீர் குரேஷி", "Cyrillic": "Самир Куреши", "Han": "萨米尔 库雷希"},
        ("Sameer Quraishi", "Samir Kureshi"), ("Qureshi Samir", "Qureshi, Samir"),
        ("S. Qureshi", "S Qureshi"), ("Samir", "Samir Rashid Qureshi"),
        ("Samirr Qureshi", "Sameer Qureshy"), ("Sаmir Qureshi", "Samir Qurеshi"),
    ),
    # --- East Asian (10 entities) ---
    EntityProfile(
        "ENT_EA_01", "east_asian", "Zhang Wei", "Wei", "Zhang",
        {"Latin": "Zhang Wei", "Han": "张伟", "Cyrillic": "Чжан Вэй",
         "Arabic": "تشانغ وي", "Devanagari": "झांग वेई", "Tamil": "ஜாங் வெய்"},
        ("Wei Zhang", "Chang Wei"), ("Zhang, Wei", "Wei Zhang"),
        ("W. Zhang", "Zhang W."), ("Wei", "Zhang Wei Ming"),
        ("Zhang Wey", "Jang Wei"), ("Zhаng Wei", "Zhang Wеi"),
    ),
    EntityProfile(
        "ENT_EA_02", "east_asian", "Li Min", "Min", "Li",
        {"Latin": "Li Min", "Han": "李敏", "Cyrillic": "Ли Минь",
         "Arabic": "لي مين", "Devanagari": "ली मिन", "Tamil": "லி மின்"},
        ("Min Li", "Lee Min"), ("Li, Min", "Min Li"),
        ("M. Li", "Li M."), ("Min", "Li Min Hua"),
        ("Li Minn", "Lee Minn"), ("Lі Min", "Li Міn"),
    ),
    EntityProfile(
        "ENT_EA_03", "east_asian", "Wang Fang", "Fang", "Wang",
        {"Latin": "Wang Fang", "Han": "王芳", "Cyrillic": "Ван Фан",
         "Arabic": "وانغ فانغ", "Devanagari": "वांग फांग", "Tamil": "வாங் பாங்"},
        ("Fang Wang", "Wong Fang"), ("Wang, Fang", "Fang Wang"),
        ("F. Wang", "Wang F."), ("Fang", "Wang Fang Mei"),
        ("Wang Faang", "Wang Fng"), ("Wаng Fang", "Wang Fаng"),
    ),
    EntityProfile(
        "ENT_EA_04", "east_asian", "Chen Lei", "Lei", "Chen",
        {"Latin": "Chen Lei", "Han": "陈磊", "Cyrillic": "Чэнь Лэй",
         "Arabic": "تشن لي", "Devanagari": "चेन लेई", "Tamil": "சென் லெய்"},
        ("Lei Chen", "Chan Lei"), ("Chen, Lei", "Lei Chen"),
        ("L. Chen", "Chen L."), ("Lei", "Chen Lei Bo"),
        ("Chen Ley", "Chun Lei"), ("Chеn Lei", "Chen Lеi"),
    ),
    EntityProfile(
        "ENT_EA_05", "east_asian", "Liu Yang", "Yang", "Liu",
        {"Latin": "Liu Yang", "Han": "刘洋", "Cyrillic": "Лю Ян",
         "Arabic": "ليو يانغ", "Devanagari": "लिउ यांग", "Tamil": "லியு யாங்"},
        ("Yang Liu", "Lau Yang"), ("Liu, Yang", "Yang Liu"),
        ("Y. Liu", "Liu Y."), ("Yang", "Liu Yang Jun"),
        ("Liou Yang", "Liu Yaang"), ("Liu Yаng", "Lіu Yang"),
    ),
    EntityProfile(
        "ENT_EA_06", "east_asian", "Zhao Jing", "Jing", "Zhao",
        {"Latin": "Zhao Jing", "Han": "赵静", "Cyrillic": "Чжао Цзин",
         "Arabic": "تشاو جينغ", "Devanagari": "झाओ जिंग", "Tamil": "ஜாவோ ஜிங்"},
        ("Jing Zhao", "Chao Jing"), ("Zhao, Jing", "Jing Zhao"),
        ("J. Zhao", "Zhao J."), ("Jing", "Zhao Jing Yu"),
        ("Zhao Jeng", "Jhao Jing"), ("Zhаo Jing", "Zhao Jіng"),
    ),
    EntityProfile(
        "ENT_EA_07", "east_asian", "Huang Tao", "Tao", "Huang",
        {"Latin": "Huang Tao", "Han": "黄涛", "Cyrillic": "Хуан Тао",
         "Arabic": "هوانغ تاو", "Devanagari": "हुआंग ताओ", "Tamil": "ஹுவாங் தாவோ"},
        ("Tao Huang", "Hwang Tao"), ("Huang, Tao", "Tao Huang"),
        ("T. Huang", "Huang T."), ("Tao", "Huang Tao Lin"),
        ("Huang Tou", "Hwang Tau"), ("Huаng Tao", "Huang Tаo"),
    ),
    EntityProfile(
        "ENT_EA_08", "east_asian", "Zhou Jie", "Jie", "Zhou",
        {"Latin": "Zhou Jie", "Han": "周杰", "Cyrillic": "Чжоу Цзе",
         "Arabic": "تشو جيه", "Devanagari": "झोउ जिए", "Tamil": "ஜோவ் ஜியே"},
        ("Jie Zhou", "Chou Chieh"), ("Zhou, Jie", "Jie Zhou"),
        ("J. Zhou", "Zhou J."), ("Jie", "Zhou Jie Wen"),
        ("Zou Jie", "Zhou Jei"), ("Zhоu Jie", "Zhou Jіe"),
    ),
    EntityProfile(
        "ENT_EA_09", "east_asian", "Lin Na", "Na", "Lin",
        {"Latin": "Lin Na", "Han": "林娜", "Cyrillic": "Линь На",
         "Arabic": "لين نا", "Devanagari": "लिन ना", "Tamil": "லின் நா"},
        ("Na Lin", "Lam Na"), ("Lin, Na", "Na Lin"),
        ("N. Lin", "Lin N."), ("Na", "Lin Na Xue"),
        ("Linn Na", "Lin Naa"), ("Lіn Na", "Lin Nа"),
    ),
    EntityProfile(
        "ENT_EA_10", "east_asian", "Sukarno", "Sukarno", "",
        {"Latin": "Sukarno", "Han": "苏加诺", "Cyrillic": "Сукарно",
         "Arabic": "سوكارنو", "Devanagari": "सुकर्णो", "Tamil": "சுகர்ணோ"},
        ("Soekarno", "Sukarna"), ("Sukarno",), ("S.",), ("Sukarno",),
        ("Sukarnoo", "Sukrno"), ("Sukаrno", "Sukarnо"), is_mononym=True,
    ),
    # --- Slavic / Cyrillic (10 entities) ---
    EntityProfile(
        "ENT_SL_01", "slavic_cyrillic", "Ivan Petrov", "Ivan", "Petrov",
        {"Latin": "Ivan Petrov", "Cyrillic": "Иван Петров", "Devanagari": "इवान पेत्रोव",
         "Tamil": "இவான் பெட்ரோவ்", "Arabic": "إيفان بيتروف", "Han": "伊万 彼得罗夫"},
        ("Iwan Petrov", "Ivan Petroff"), ("Petrov Ivan", "Петров Иван", "Petrov, Ivan"),
        ("I. Petrov", "I Petrov"), ("Ivan", "Ivan Sergeyevich Petrov"),
        ("Ivann Petrov", "Ivan Petrow"), ("Ivаn Petrov", "Ivan Реtrov"),
    ),
    EntityProfile(
        "ENT_SL_02", "slavic_cyrillic", "Elena Volkova", "Elena", "Volkova",
        {"Latin": "Elena Volkova", "Cyrillic": "Елена Волкова", "Devanagari": "एलेना वोल्कोवा",
         "Tamil": "எலெனா வோல்கோவா", "Arabic": "إيلينا فولكوفا", "Han": "叶莲娜 沃尔科娃"},
        ("Yelena Volkova", "Jelena Volkova"), ("Volkova Elena", "Volkova, Elena"),
        ("E. Volkova", "E Volkova"), ("Elena", "Elena Ivanovna Volkova"),
        ("Elenna Volkova", "Elena Wolkova"), ("Elеna Volkova", "Elena Vоlkova"),
    ),
    EntityProfile(
        "ENT_SL_03", "slavic_cyrillic", "Sergei Sokolov", "Sergei", "Sokolov",
        {"Latin": "Sergei Sokolov", "Cyrillic": "Сергей Соколов", "Devanagari": "सर्गेई सोकोलोव",
         "Tamil": "செர்கெய் சோகோலோவ்", "Arabic": "سيرغي سوكولوف", "Han": "谢尔盖 索科洛夫"},
        ("Sergey Sokolov", "Sergiy Sokolov"), ("Sokolov Sergei", "Sokolov, Sergei"),
        ("S. Sokolov", "S Sokolov"), ("Sergei", "Sergei Petrovich Sokolov"),
        ("Sergej Sokolov", "Sergei Sokoloff"), ("Sеrgei Sokolov", "Sergei Sоkolov"),
    ),
    EntityProfile(
        "ENT_SL_04", "slavic_cyrillic", "Olga Smirnova", "Olga", "Smirnova",
        {"Latin": "Olga Smirnova", "Cyrillic": "Ольга Смирнова", "Devanagari": "ओल्गा स्मिरनोवा",
         "Tamil": "ஓல்கா ஸ்மிர்னோவா", "Arabic": "أولغا سميرنوفا", "Han": "奥尔加 斯米尔诺娃"},
        ("Olha Smirnova", "Olga Smirnowa"), ("Smirnova Olga", "Smirnova, Olga"),
        ("O. Smirnova", "O Smirnova"), ("Olga", "Olga Viktorovna Smirnova"),
        ("Olgah Smirnova", "Olga Smyrnova"), ("Оlga Smirnova", "Olga Smirnоva"),
    ),
    EntityProfile(
        "ENT_SL_05", "slavic_cyrillic", "Dmitry Morozov", "Dmitry", "Morozov",
        {"Latin": "Dmitry Morozov", "Cyrillic": "Дмитрий Морозов", "Devanagari": "दिमित्री मोरोजोव",
         "Tamil": "டிமிட்ரி மொரோசோவ்", "Arabic": "ديمتري موروزوف", "Han": "德米特里 莫罗佐夫"},
        ("Dmitri Morozov", "Dmitriy Morozov"), ("Morozov Dmitry", "Morozov, Dmitry"),
        ("D. Morozov", "D Morozov"), ("Dmitry", "Dmitry Alexeyevich Morozov"),
        ("Dimitry Morozov", "Dmitry Morosov"), ("Dmіtry Morozov", "Dmitry Mоrozov"),
    ),
    EntityProfile(
        "ENT_SL_06", "slavic_cyrillic", "Natasha Pavlova", "Natasha", "Pavlova",
        {"Latin": "Natasha Pavlova", "Cyrillic": "Наташа Павлова", "Devanagari": "नताशा पावलोवा",
         "Tamil": "நடாஷா பாவ்லோவா", "Arabic": "ناتاشا بافلوفا", "Han": "娜塔莎 巴甫洛娃"},
        ("Natascha Pavlova", "Natasha Pawlowa"), ("Pavlova Natasha", "Pavlova, Natasha"),
        ("N. Pavlova", "N Pavlova"), ("Natasha", "Natasha Andreyevna Pavlova"),
        ("Nataasha Pavlova", "Natasha Pavlowa"), ("Nаtasha Pavlova", "Natasha Рavlova"),
    ),
    EntityProfile(
        "ENT_SL_07", "slavic_cyrillic", "Alexei Kuznetsov", "Alexei", "Kuznetsov",
        {"Latin": "Alexei Kuznetsov", "Cyrillic": "Алексей Кузнецов", "Devanagari": "अलेक्सी कुजनेत्सोव",
         "Tamil": "அலெக்செய் குஸ்நெட்சோவ்", "Arabic": "أليكسي كوزنيتسوف", "Han": "阿列克谢 库兹涅佐夫"},
        ("Aleksey Kuznetsov", "Alexey Kuznetsov"), ("Kuznetsov Alexei", "Kuznetsov, Alexei"),
        ("A. Kuznetsov", "A Kuznetsov"), ("Alexei", "Alexei Mikhailovich Kuznetsov"),
        ("Alexei Kusnetsov", "Alexei Kuznetzov"), ("Alеxei Kuznetsov", "Alexei Kuznеtsov"),
    ),
    EntityProfile(
        "ENT_SL_08", "slavic_cyrillic", "Tatiana Orlova", "Tatiana", "Orlova",
        {"Latin": "Tatiana Orlova", "Cyrillic": "Татьяна Орлова", "Devanagari": "तात्याना ओरलोवा",
         "Tamil": "டாட்டியானா ஓர்லோவா", "Arabic": "تاتيانا أورلوفا", "Han": "塔季扬娜 奥尔洛娃"},
        ("Tatyana Orlova", "Tatjana Orlova"), ("Orlova Tatiana", "Orlova, Tatiana"),
        ("T. Orlova", "T Orlova"), ("Tatiana", "Tatiana Nikolayevna Orlova"),
        ("Tatianna Orlova", "Tatiana Orlowa"), ("Tаtiana Orlova", "Tatiana Оrlova"),
    ),
    EntityProfile(
        "ENT_SL_09", "slavic_cyrillic", "Nikolai Fedorov", "Nikolai", "Fedorov",
        {"Latin": "Nikolai Fedorov", "Cyrillic": "Николай Федоров", "Devanagari": "निकोलाई फेदोरोव",
         "Tamil": "நிகோலாய் பெடோரோவ்", "Arabic": "نيكولاي فيدوروف", "Han": "尼古拉 费奥多罗夫"},
        ("Nikolay Fyodorov", "Nicolai Fedorov"), ("Fedorov Nikolai", "Fedorov, Nikolai"),
        ("N. Fedorov", "N Fedorov"), ("Nikolai", "Nikolai Olegovich Fedorov"),
        ("Nikolai Fedoroff", "Nikolaj Fedorov"), ("Nikоlai Fedorov", "Nikolai Fеdorov"),
    ),
    EntityProfile(
        "ENT_SL_10", "slavic_cyrillic", "Boris", "Boris", "",
        {"Latin": "Boris", "Cyrillic": "Борис", "Devanagari": "बोरिस",
         "Tamil": "போரிஸ்", "Arabic": "بوريس", "Han": "鲍里斯"},
        ("Borys", "Borris"), ("Boris",), ("B.",), ("Boris",),
        ("Boriss", "Boryss"), ("Bоris", "Воris"), is_mononym=True,
    ),
    # --- Western / Latin (10 entities) ---
    EntityProfile(
        "ENT_WL_01", "western_latin", "David Miller", "David", "Miller",
        {"Latin": "David Miller", "Devanagari": "डेविड मिलर", "Tamil": "டேவிட் மில்லர்",
         "Arabic": "ديفيد ميلر", "Cyrillic": "Дэвид Миллер", "Han": "戴维 米勒"},
        ("Dave Miller", "Davide Miller"), ("Miller David", "Miller, David"),
        ("D. Miller", "D Miller"), ("David", "David John Miller"),
        ("Daviid Miller", "David Millar"), ("Dаvid Miller", "David Міller"),
    ),
    EntityProfile(
        "ENT_WL_02", "western_latin", "Maria Garcia", "Maria", "Garcia",
        {"Latin": "Maria Garcia", "Devanagari": "मारिया गार्सिया", "Tamil": "மரியா கார்சியா",
         "Arabic": "ماريا غارسيا", "Cyrillic": "Мария Гарсия", "Han": "玛丽亚 加西亚"},
        ("María García", "Mariya Garsiya"), ("Garcia Maria", "Garcia, Maria"),
        ("M. Garcia", "M Garcia"), ("Maria", "Maria Elena Garcia"),
        ("Maria Garzia", "Mariah Garcia"), ("Mаria Garcia", "Maria Gаrcia"),
    ),
    EntityProfile(
        "ENT_WL_03", "western_latin", "Thomas Weber", "Thomas", "Weber",
        {"Latin": "Thomas Weber", "Devanagari": "थॉमस वेबर", "Tamil": "தாமஸ் வெபர்",
         "Arabic": "توماس ويبر", "Cyrillic": "Томас Вебер", "Han": "托马斯 韦伯"},
        ("Tomas Weber", "Thomas Webber"), ("Weber Thomas", "Weber, Thomas"),
        ("T. Weber", "T Weber"), ("Thomas", "Thomas Karl Weber"),
        ("Thomass Weber", "Thomas Wever"), ("Thоmas Weber", "Thomas Wеber"),
    ),
    EntityProfile(
        "ENT_WL_04", "western_latin", "Claire Dubois", "Claire", "Dubois",
        {"Latin": "Claire Dubois", "Devanagari": "क्लेयर डुबोइस", "Tamil": "கிளேர் டுபாய்ஸ்",
         "Arabic": "كلير دوبوا", "Cyrillic": "Клэр Дюбуа", "Han": "克莱尔 杜布瓦"},
        ("Clare Dubois", "Claire Duboys"), ("Dubois Claire", "Dubois, Claire"),
        ("C. Dubois", "C Dubois"), ("Claire", "Claire Sophie Dubois"),
        ("Clair Dubois", "Claire Duboi"), ("Clаire Dubois", "Claire Dubоis"),
    ),
    EntityProfile(
        "ENT_WL_05", "western_latin", "Patrick O'Brien", "Patrick", "O'Brien",
        {"Latin": "Patrick O'Brien", "Devanagari": "पैट्रिक ओब्रायन", "Tamil": "பேட்ரிக் ஓபிரையன்",
         "Arabic": "باتريك أوبراين", "Cyrillic": "Патрик О'Брайен", "Han": "帕特里克 奥布莱恩"},
        ("Patrick OBrien", "Patrik O'Brian"), ("O'Brien Patrick", "O'Brien, Patrick"),
        ("P. O'Brien", "P OBrien"), ("Patrick", "Patrick Sean O'Brien"),
        ("Patrik OBrien", "Patrick Obrien"), ("Pаtrick O'Brien", "Patrick О'Brien"),
    ),
    EntityProfile(
        "ENT_WL_06", "western_latin", "Lucas Martin", "Lucas", "Martin",
        {"Latin": "Lucas Martin", "Devanagari": "लुकास मार्टिन", "Tamil": "லூகாஸ் மார்ட்டின்",
         "Arabic": "لوكاس مارتن", "Cyrillic": "Лукас Мартин", "Han": "卢卡斯 马丁"},
        ("Lukas Martin", "Lucas Marten"), ("Martin Lucas", "Martin, Lucas"),
        ("L. Martin", "L Martin"), ("Lucas", "Lucas Paul Martin"),
        ("Lucass Martin", "Lucas Martinn"), ("Lucаs Martin", "Lucas Mаrtin"),
    ),
    EntityProfile(
        "ENT_WL_07", "western_latin", "Sofia Rossi", "Sofia", "Rossi",
        {"Latin": "Sofia Rossi", "Devanagari": "सोफिया रोसी", "Tamil": "சோபியா ரோஸி",
         "Arabic": "صوفيا روسي", "Cyrillic": "София Росси", "Han": "索菲亚 罗西"},
        ("Sophia Rossi", "Sofiya Rossi"), ("Rossi Sofia", "Rossi, Sofia"),
        ("S. Rossi", "S Rossi"), ("Sofia", "Sofia Chiara Rossi"),
        ("Sofya Rossi", "Sofia Rosi"), ("Sоfia Rossi", "Sofia Rоssi"),
    ),
    EntityProfile(
        "ENT_WL_08", "western_latin", "Daniel Carter", "Daniel", "Carter",
        {"Latin": "Daniel Carter", "Devanagari": "डैनियल कार्टर", "Tamil": "டேனியல் கார்ட்டர்",
         "Arabic": "دانيال كارتر", "Cyrillic": "Дэниел Картер", "Han": "丹尼尔 卡特"},
        ("Dan Carter", "Danyel Carter"), ("Carter Daniel", "Carter, Daniel"),
        ("D. Carter", "D Carter"), ("Daniel", "Daniel James Carter"),
        ("Daniell Carter", "Daniel Cartar"), ("Dаniel Carter", "Daniel Cаrter"),
    ),
    EntityProfile(
        "ENT_WL_09", "western_latin", "Hannah Brooks", "Hannah", "Brooks",
        {"Latin": "Hannah Brooks", "Devanagari": "हाना ब्रुक्स", "Tamil": "ஹன்னா புரூக்ஸ்",
         "Arabic": "هانا بروكس", "Cyrillic": "Ханна Брукс", "Han": "汉娜 布鲁克斯"},
        ("Hanna Brooks", "Hannah Brookes"), ("Brooks Hannah", "Brooks, Hannah"),
        ("H. Brooks", "H Brooks"), ("Hannah", "Hannah Grace Brooks"),
        ("Hannaa Brooks", "Hana Bruks"), ("Hаnnah Brooks", "Hannah Brооks"),
    ),
    EntityProfile(
        "ENT_WL_10", "western_latin", "Robert Taylor", "Robert", "Taylor",
        {"Latin": "Robert Taylor", "Devanagari": "रॉबर्ट टेलर", "Tamil": "ராபர்ட் டெய்லர்",
         "Arabic": "روبرت تايلور", "Cyrillic": "Роберт Тейлор", "Han": "罗伯特 泰勒"},
        ("Rob Taylor", "Robert Tailer"), ("Taylor Robert", "Taylor, Robert"),
        ("R. Taylor", "R Taylor"), ("Robert", "Robert Alan Taylor"),
        ("Robertt Taylor", "Robert Tayler"), ("Rоbert Taylor", "Robert Tаylor"),
    ),
]


def _assign_entity_splits() -> dict[str, str]:
    """Deterministically partition entity clusters into train / val / test.

    Guarantees balanced origin-group representation across every split and zero
    entity leakage between splits.
    """
    split_map: dict[str, str] = {}
    by_group: dict[str, list[EntityProfile]] = {}
    for prof in _ENTITY_PROFILES:
        by_group.setdefault(prof.origin_group, []).append(prof)

    # Out of 10 entities per group: 5 train, 2 val (calibration), 3 test.
    for group_entities in by_group.values():
        for idx, prof in enumerate(group_entities):
            if idx < 5:
                split_map[prof.entity_id] = "train"
            elif idx < 7:
                split_map[prof.entity_id] = "val"
            else:
                split_map[prof.entity_id] = "test"
    return split_map


def _canonical_script_pair(s1: str, s2: str) -> str:
    return "-".join(sorted((s1, s2)))


def _make_record(
    pair_id: str,
    e1: EntityProfile,
    e2: EntityProfile,
    name1: str,
    name2: str,
    category: str,
    label: str,
    split: str,
    origin_group: str,
    notes: str = "",
) -> dict[str, Any]:
    s1 = detect_script_six(name1)
    s2 = detect_script_six(name2)
    return {
        "pair_id": pair_id,
        "entity_id_1": e1.entity_id,
        "entity_id_2": e2.entity_id,
        "name1": name1,
        "name2": name2,
        "script1": s1,
        "script2": s2,
        "script_pair": _canonical_script_pair(s1, s2),
        "category": category,
        "label": label,
        "label_source": "synthetic_assumed",
        "origin_group": origin_group,
        "split": split,
        "notes": notes,
    }


def build_name_atlas(seed: int = 42) -> list[dict[str, Any]]:
    """Build the reproducible six-script Name Atlas dataset."""
    rng = random.Random(seed)
    split_map = _assign_entity_splits()
    records: list[dict[str, Any]] = []
    idx = 1

    script_keys = ("Latin", "Devanagari", "Tamil", "Arabic", "Cyrillic", "Han")

    # 1. Positive pairs per entity (cross-script, same-script, order, initial,
    #    missing-part, mononym, spelling, homoglyph).
    for prof in _ENTITY_PROFILES:
        split = split_map[prof.entity_id]
        latin_name = prof.scripts["Latin"]

        # Latin <-> every non-Latin script
        for sc in script_keys[1:]:
            records.append(_make_record(
                f"NA_{idx:04d}", prof, prof, latin_name, prof.scripts[sc],
                "single_name" if prof.is_mononym else "cross_script",
                "match", split, prof.origin_group,
                f"Latin to {sc} cross-script pair",
            ))
            idx += 1

        # Non-Latin <-> non-Latin cross-script pairs (sampled deterministically so
        # all 15 script pairs are represented across splits)
        non_latin = list(script_keys[1:])
        for a_i in range(len(non_latin)):
            for b_i in range(a_i + 1, len(non_latin)):
                if (idx + a_i + b_i) % 2 == 0:
                    s_a, s_b = non_latin[a_i], non_latin[b_i]
                    records.append(_make_record(
                        f"NA_{idx:04d}", prof, prof, prof.scripts[s_a], prof.scripts[s_b],
                        "cross_script", "match", split, prof.origin_group,
                        f"{s_a} to {s_b} cross-script pair",
                    ))
                    idx += 1

        # Same-script case/normalization pair
        records.append(_make_record(
            f"NA_{idx:04d}", prof, prof, latin_name, latin_name.upper(),
            "same_script", "match", split, prof.origin_group,
            "Case normalization within Latin script",
        ))
        idx += 1

        # Romanization variants
        for rom in prof.romanizations[:2]:
            records.append(_make_record(
                f"NA_{idx:04d}", prof, prof, latin_name, rom,
                "romanization_variant", "match", split, prof.origin_group,
                "Alternative romanization",
            ))
            idx += 1

        if not prof.is_mononym:
            # Name order variation (same-script & cross-script)
            records.append(_make_record(
                f"NA_{idx:04d}", prof, prof, latin_name, prof.order_variants[0],
                "name_order", "match", split, prof.origin_group,
                "Family-name / given-name order swap",
            ))
            idx += 1

            # Initial expansion / movement
            records.append(_make_record(
                f"NA_{idx:04d}", prof, prof, prof.initial_variants[0], latin_name,
                "initial_expansion", "match", split, prof.origin_group,
                "Initial to full given-name expansion",
            ))
            idx += 1

            # Missing / additional name parts (middle/patronymic or dropped surname)
            records.append(_make_record(
                f"NA_{idx:04d}", prof, prof, latin_name, prof.missing_part_variants[1],
                "missing_or_additional_part", "match", split, prof.origin_group,
                "Additional middle/patronymic part",
            ))
            idx += 1

        # Spelling variation
        records.append(_make_record(
            f"NA_{idx:04d}", prof, prof, latin_name, prof.spelling_variants[0],
            "spelling_variation", "match", split, prof.origin_group,
            "Phonetic/orthographic spelling variation",
        ))
        idx += 1

        # Unicode / homoglyph variation
        records.append(_make_record(
            f"NA_{idx:04d}", prof, prof, latin_name, prof.homoglyph_variants[0],
            "unicode_homoglyph", "match", split, prof.origin_group,
            "Mixed-script Cyrillic/Greek homoglyph lookalike",
        ))
        idx += 1

    # 2. Hard Negative pairs strictly within each split (zero entity leakage).
    by_split: dict[str, list[EntityProfile]] = {"train": [], "val": [], "test": []}
    for prof in _ENTITY_PROFILES:
        by_split[split_map[prof.entity_id]].append(prof)

    for split_name, entities in by_split.items():
        # Pair every entity with several distinct entities in the same split,
        # including same-origin-group pairs (hardest negatives) and cross-script negatives.
        for i, e1 in enumerate(entities):
            # Same-origin negative (when available in same split)
            same_group = [e for e in entities if e.entity_id != e1.entity_id and e.origin_group == e1.origin_group]
            diff_group = [e for e in entities if e.entity_id != e1.entity_id and e.origin_group != e1.origin_group]

            for e2 in same_group[:2]:
                sc1 = script_keys[(i + 0) % len(script_keys)]
                sc2 = script_keys[(i + 1) % len(script_keys)]
                records.append(_make_record(
                    f"NA_{idx:04d}", e1, e2, e1.scripts["Latin"], e2.scripts["Latin"],
                    "hard_negative", "non_match", split_name, e1.origin_group,
                    "Different synthetic identity within same naming tradition",
                ))
                idx += 1
                records.append(_make_record(
                    f"NA_{idx:04d}", e1, e2, e1.scripts[sc1], e2.scripts[sc2],
                    "hard_negative", "non_match", split_name, e1.origin_group,
                    f"Cross-script hard negative ({sc1} vs {sc2})",
                ))
                idx += 1

            # Shared-surname synthetic hard negative (same family name, different given name)
            if not e1.is_mononym and same_group:
                e2 = same_group[0]
                if not e2.is_mononym:
                    synthetic_shared = f"{e2.given_latin} {e1.family_latin}"
                    records.append(_make_record(
                        f"NA_{idx:04d}", e1, e2, e1.scripts["Latin"], synthetic_shared,
                        "hard_negative", "non_match", split_name, e1.origin_group,
                        "Shared surname but distinct given name",
                    ))
                    idx += 1

            # Cross-group negatives across scripts so every origin group has ample negatives
            sampled_diff = rng.sample(diff_group, min(3, len(diff_group)))
            for j, e2 in enumerate(sampled_diff):
                sc_alt = script_keys[(i + j + 1) % len(script_keys)]
                records.append(_make_record(
                    f"NA_{idx:04d}", e1, e2, e1.scripts["Latin"], e2.scripts[sc_alt],
                    "hard_negative", "non_match", split_name, e1.origin_group,
                    f"Cross-origin negative (Latin vs {sc_alt})",
                ))
                idx += 1
                # Reverse script order negative
                records.append(_make_record(
                    f"NA_{idx:04d}", e1, e2, e1.scripts[sc_alt], e2.scripts["Latin"],
                    "hard_negative", "non_match", split_name, e1.origin_group,
                    f"Cross-origin negative ({sc_alt} vs Latin)",
                ))
                idx += 1

    return records


def compute_dataset_statistics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute transparent statistics for Name Atlas."""
    by_split = Counter(r["split"] for r in records)
    by_label = Counter(r["label"] for r in records)
    by_category = Counter(r["category"] for r in records)
    by_script_pair = Counter(r["script_pair"] for r in records)
    by_origin_group = Counter(r["origin_group"] for r in records)
    by_label_source = Counter(r["label_source"] for r in records)

    # Verify zero entity leakage across splits
    split_entities: dict[str, set[str]] = {"train": set(), "val": set(), "test": set()}
    for r in records:
        split_entities[r["split"]].add(r["entity_id_1"])
        split_entities[r["split"]].add(r["entity_id_2"])

    leakage_pairs = {
        "train_val_overlap": len(split_entities["train"] & split_entities["val"]),
        "train_test_overlap": len(split_entities["train"] & split_entities["test"]),
        "val_test_overlap": len(split_entities["val"] & split_entities["test"]),
    }

    return {
        "dataset_name": "NAAM Name Atlas (Six-Script Synthetic Benchmark)",
        "total_pairs": len(records),
        "unique_entities": len({e for s in split_entities.values() for e in s}),
        "entities_per_split": {k: len(v) for k, v in split_entities.items()},
        "leakage_check": leakage_pairs,
        "splits": dict(sorted(by_split.items())),
        "labels": dict(sorted(by_label.items())),
        "categories": dict(sorted(by_category.items())),
        "script_pairs": dict(sorted(by_script_pair.items())),
        "origin_groups_audit_only": dict(sorted(by_origin_group.items())),
        "label_sources": dict(sorted(by_label_source.items())),
        "governance_notice": (
            "All pairs in Name Atlas use synthetic_assumed labels for research and "
            "capstone benchmarking. They are NOT verified real-world identity ground truth."
        ),
    }


def export_name_atlas(output_dir: Path | None = None, seed: int = 42) -> dict[str, Any]:
    """Generate and persist Name Atlas JSONL splits and statistics report."""
    base = output_dir or DATA_DIR
    processed_dir = base / "processed"
    splits_dir = base / "splits"
    reports_dir = base / "reports"
    for d in (processed_dir, splits_dir, reports_dir):
        d.mkdir(parents=True, exist_ok=True)

    records = build_name_atlas(seed=seed)
    stats = compute_dataset_statistics(records)

    full_path = processed_dir / "name_atlas.jsonl"
    with full_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    for split_name in ("train", "val", "test"):
        split_path = splits_dir / f"{split_name}.jsonl"
        with split_path.open("w", encoding="utf-8") as fh:
            for rec in records:
                if rec["split"] == split_name:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    stats_path = reports_dir / "dataset_statistics.json"
    with stats_path.open("w", encoding="utf-8") as fh:
        json.dump(stats, fh, indent=2, ensure_ascii=False)

    return stats


def load_split(split: str, base_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load a persisted split ('train', 'val', 'test'), building on demand if missing."""
    base = base_dir or DATA_DIR
    split_path = base / "splits" / f"{split}.jsonl"
    if not split_path.exists():
        export_name_atlas(base)
    with split_path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_entity_gallery() -> list[dict[str, Any]]:
    """Return all entity profiles and their script renderings (for retrieval gallery)."""
    split_map = _assign_entity_splits()
    gallery: list[dict[str, Any]] = []
    for prof in _ENTITY_PROFILES:
        gallery.append({
            "entity_id": prof.entity_id,
            "canonical_latin": prof.canonical_latin,
            "scripts": dict(prof.scripts),
            "origin_group": prof.origin_group,
            "split": split_map[prof.entity_id],
        })
    return gallery
