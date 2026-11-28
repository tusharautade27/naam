"""Six-script Unicode detection, confusable folding, and transliteration.

Supports all six mentor-required scripts:
1. Latin
2. Devanagari
3. Tamil
4. Arabic
5. Cyrillic
6. Han (Chinese)

Preserves backward compatibility with ``app.matching.transliteration`` while
providing comprehensive cross-script romanization, consonant-skeleton phonetic
codes, and mixed-script homoglyph detection.
"""

from __future__ import annotations

import unicodedata
from functools import lru_cache

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate as indic_transliterate

from app.matching.name_matcher import normalize_name
from app.matching.transliteration import generate_devanagari_latin_candidates

SUPPORTED_SCRIPTS = (
    "Latin",
    "Devanagari",
    "Tamil",
    "Arabic",
    "Cyrillic",
    "Han",
)

# Cyrillic and Greek characters commonly abused in mixed-script homoglyph attacks
# against Latin names. Applied only when a token mixes Latin + confusable glyphs.
_CONFUSABLE_TO_LATIN: dict[str, str] = {
    "\u0430": "a",  # Cyrillic а
    "\u0410": "a",  # Cyrillic А
    "\u0435": "e",  # Cyrillic е
    "\u0415": "e",  # Cyrillic Е
    "\u043e": "o",  # Cyrillic о
    "\u041e": "o",  # Cyrillic О
    "\u0440": "p",  # Cyrillic р
    "\u0420": "p",  # Cyrillic Р
    "\u0441": "c",  # Cyrillic с
    "\u0421": "c",  # Cyrillic С
    "\u0445": "x",  # Cyrillic х
    "\u0425": "x",  # Cyrillic Х
    "\u0443": "y",  # Cyrillic у
    "\u0423": "y",  # Cyrillic У
    "\u0456": "i",  # Cyrillic і
    "\u0406": "i",  # Cyrillic І
    "\u0458": "j",  # Cyrillic ј
    "\u0408": "j",  # Cyrillic Ј
    "\u043a": "k",  # Cyrillic к
    "\u041a": "k",  # Cyrillic К
    "\u043c": "m",  # Cyrillic м
    "\u041c": "m",  # Cyrillic М
    "\u043d": "h",  # Cyrillic н
    "\u041d": "h",  # Cyrillic Н
    "\u0442": "t",  # Cyrillic т
    "\u0422": "t",  # Cyrillic Т
    "\u0432": "b",  # Cyrillic в
    "\u0412": "b",  # Cyrillic В
    "\u03b1": "a",  # Greek α
    "\u0391": "a",  # Greek Α
    "\u03b5": "e",  # Greek ε
    "\u0395": "e",  # Greek Ε
    "\u03bf": "o",  # Greek ο
    "\u039f": "o",  # Greek Ο
    "\u03c1": "p",  # Greek ρ
    "\u03a1": "p",  # Greek Ρ
    "\u03ba": "k",  # Greek κ
    "\u039a": "k",  # Greek Κ
    "\u03b9": "i",  # Greek ι
    "\u0399": "i",  # Greek Ι
}

_CYRILLIC_DIGRAPHS_AND_CHARS: dict[str, str] = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "і": "i", "ї": "yi", "є": "ye", "ґ": "g", "ў": "w",
}

_ARABIC_TO_LATIN: dict[str, str] = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "a", "ٱ": "a", "ى": "a",
    "ب": "b", "ت": "t", "ث": "th", "ج": "j", "ح": "h", "خ": "kh",
    "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s", "ش": "sh",
    "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh",
    "ف": "f", "ق": "q", "ك": "k", "گ": "g", "پ": "p", "چ": "ch",
    "ژ": "zh", "ڤ": "v", "ل": "l", "م": "m", "ن": "n", "ه": "h",
    "ة": "a", "و": "u", "ؤ": "u", "ي": "i", "ئ": "i", "ء": "",
    "\u064e": "a", "\u064f": "u", "\u0650": "i", "\u0651": "", "\u0652": "",
    "\u064b": "an", "\u064c": "un", "\u064d": "in", "\u0640": "",
}

# Curated Pinyin lookup covering common Chinese surnames, given-name characters,
# and standard phonetic transcription characters used for foreign names.
_HAN_PINYIN: dict[str, str] = {
    "王": "wang", "李": "li", "张": "zhang", "張": "zhang", "刘": "liu", "劉": "liu",
    "陈": "chen", "陳": "chen", "杨": "yang", "楊": "yang", "黄": "huang", "黃": "huang",
    "赵": "zhao", "趙": "zhao", "吴": "wu", "吳": "wu", "周": "zhou", "徐": "xu",
    "孙": "sun", "孫": "sun", "马": "ma", "馬": "ma", "朱": "zhu", "胡": "hu",
    "郭": "guo", "何": "he", "林": "lin", "高": "gao", "罗": "luo", "羅": "luo",
    "郑": "zheng", "鄭": "zheng", "梁": "liang", "谢": "xie", "謝": "xie",
    "宋": "song", "唐": "tang", "许": "xu", "許": "xu", "韩": "han", "韓": "han",
    "邓": "deng", "鄧": "deng", "冯": "feng", "馮": "feng", "曹": "cao", "彭": "peng",
    "曾": "zeng", "萧": "xiao", "蕭": "xiao", "田": "tian", "董": "dong", "袁": "yuan",
    "潘": "pan", "于": "yu", "蒋": "jiang", "蔣": "jiang", "蔡": "cai", "余": "yu",
    "杜": "du", "叶": "ye", "葉": "ye", "程": "cheng", "苏": "su", "蘇": "su",
    "魏": "wei", "吕": "lv", "呂": "lv", "丁": "ding", "任": "ren", "沈": "shen",
    "姚": "yao", "卢": "lu", "盧": "lu", "姜": "jiang", "崔": "cui", "钟": "zhong",
    "譚": "tan", "谭": "tan", "陆": "lu", "陸": "lu", "汪": "wang", "范": "fan",
    "金": "jin", "石": "shi", "廖": "liao", "贾": "jia", "夏": "xia", "韦": "wei",
    "付": "fu", "方": "fang", "白": "bai", "邹": "zou", "孟": "meng", "熊": "xiong",
    "秦": "qin", "邱": "qiu", "江": "jiang", "尹": "yin", "薛": "xue", "闫": "yan",
    "段": "duan", "雷": "lei", "侯": "hou", "龙": "long", "龍": "long", "史": "shi",
    "陶": "tao", "黎": "li", "贺": "he", "顾": "gu", "毛": "mao", "郝": "hao",
    "龚": "gong", "邵": "shao", "万": "wan", "钱": "qian", "严": "yan", "覃": "qin",
    # Common given name & phonetic transcription characters
    "伟": "wei", "敏": "min", "芳": "fang", "静": "jing", "磊": "lei", "军": "jun",
    "杰": "jie", "涛": "tao", "超": "chao", "明": "ming", "华": "hua", "强": "qiang",
    "平": "ping", "刚": "gang", "勇": "yong", "艳": "yan", "娜": "na", "丽": "li",
    "秀": "xiu", "英": "ying", "兰": "lan", "霞": "xia", "燕": "yan", "飞": "fei",
    "辉": "hui", "波": "bo", "宇": "yu", "浩": "hao", "博": "bo", "文": "wen",
    "俊": "jun", "凯": "kai", "鑫": "xin", "婷": "ting", "雪": "xue", "慧": "hui",
    "拉": "la", "尔": "er", "穆": "mu", "罕": "han", "默": "mo", "德": "de",
    "阿": "a", "里": "li", "伊": "yi", "彼": "bi", "得": "de", "夫": "fu",
    "亚": "ya", "力": "li", "山": "shan", "大": "da", "沙": "sha", "玛": "ma",
    "普": "pu", "雅": "ya", "米": "mi", "特": "te", "克": "ke", "斯": "si",
    "坦": "tan", "安": "an", "达": "da", "吉": "ji", "卡": "ka", "维": "wei",
    "妮": "ni", "娜": "na", "图": "tu", "巴": "ba", "索": "suo", "罗": "luo",
    "哈": "ha", "桑": "sang", "扎": "zha", "曼": "man", "帕": "pa", "蒂": "di",
    "乔": "qiao", "治": "zhi", "约": "yue", "翰": "han", "保": "bao", "麦": "mai",
    "克": "ke", "戴": "dai", "维": "wei", "森": "sen", "托": "tuo", "马": "ma",
    "海": "hai", "东": "dong", "南": "nan", "西": "xi", "北": "bei", "天": "tian",
    "欣": "xin", "悦": "yue", "晨": "chen", "阳": "yang", "瑞": "rui", "泽": "ze",
    "子": "zi", "涵": "han", "轩": "xuan", "雨": "yu", "桐": "tong", "佳": "jia",
    "思": "si", "颖": "ying", "琳": "lin", "洁": "jie", "梅": "mei", "红": "hong",
    "国": "guo", "建": "jian", "志": "zhi", "永": "yong", "兴": "xing", "荣": "rong",
    "丹": "dan", "什": "shi", "优": "you", "伯": "bo", "佐": "zuo", "兹": "zi",
    "农": "nong", "列": "lie", "加": "jia", "勒": "le", "古": "gu", "塔": "ta",
    "多": "duo", "奈": "nai", "奥": "ao", "姆": "mu", "娃": "wa", "季": "ji",
    "尼": "ni", "布": "bu", "希": "xi", "库": "ku", "恩": "en", "扬": "yang",
    "汉": "han", "沃": "wo", "法": "fa", "泰": "tai", "洋": "yang", "洛": "luo",
    "涅": "nie", "瓦": "wa", "甫": "fu", "盖": "gai", "福": "fu", "科": "ke",
    "立": "li", "素": "su", "纳": "na", "耶": "ye", "艾": "ai", "莉": "li",
    "莎": "sha", "莫": "mo", "莱": "lai", "莲": "lian", "菲": "fei", "萨": "sa",
    "诺": "nuo", "费": "fei", "赛": "sai", "迈": "mai", "迪": "di", "鲁": "lu",
    "鲍": "bao", "泽": "ze", "伊": "yi", "万": "wan", "夫": "fu", "奥": "ao",
}


def classify_char_script(char: str) -> str | None:
    """Return the script name for an alphabetic character, or None if non-alpha."""
    if not char.isalpha():
        return None
    cp = ord(char)
    if 0x0900 <= cp <= 0x097F:
        return "Devanagari"
    if 0x0B80 <= cp <= 0x0BFF:
        return "Tamil"
    if (0x0600 <= cp <= 0x06FF) or (0x0750 <= cp <= 0x077F) or (0x08A0 <= cp <= 0x08FF):
        return "Arabic"
    if (0x0400 <= cp <= 0x04FF) or (0x0500 <= cp <= 0x052F):
        return "Cyrillic"
    if (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF):
        return "Han"
    if "LATIN" in unicodedata.name(char, ""):
        return "Latin"
    return "Other"


def detect_script_six(name: str) -> str:
    """Detect script across Latin, Devanagari, Tamil, Arabic, Cyrillic, Han."""
    scripts = set()
    for ch in name:
        sc = classify_char_script(ch)
        if sc is not None:
            scripts.add(sc)
    if not scripts:
        return "Unknown"
    if len(scripts) > 1:
        return "Mixed"
    return scripts.pop()


def detect_token_scripts(name: str) -> list[dict[str, str]]:
    """Return per-token script breakdown and homoglyph flags."""
    tokens = normalize_name(name).split()
    out: list[dict[str, str | bool]] = []
    for tok in tokens:
        scripts = {s for c in tok if (s := classify_char_script(c)) is not None}
        has_homoglyph = (
            "Latin" in scripts
            and len(scripts) > 1
            and any(c in _CONFUSABLE_TO_LATIN for c in tok)
        )
        script_label = (
            "Unknown" if not scripts else ("Mixed" if len(scripts) > 1 else next(iter(scripts)))
        )
        out.append({
            "token": tok,
            "script": script_label,
            "scripts_present": sorted(scripts),
            "mixed_confusable": has_homoglyph,
        })
    return out  # type: ignore[return-value]


def fold_mixed_confusables(name: str) -> tuple[str, bool]:
    """Fold Cyrillic/Greek homoglyphs inside Latin-dominant or mixed tokens.

    Pure Cyrillic or pure Greek names are NOT folded here, preserving genuine
    Cyrillic script identity. Returns ``(folded_text, homoglyph_detected)``.
    """
    tokens = name.split()
    if not tokens:
        return name, False

    folded_tokens: list[str] = []
    any_folded = False
    for tok in tokens:
        scripts = {s for c in tok if (s := classify_char_script(c)) is not None}
        if "Latin" in scripts and len(scripts) > 1:
            chars = []
            tok_folded = False
            for ch in tok:
                if ch in _CONFUSABLE_TO_LATIN:
                    chars.append(_CONFUSABLE_TO_LATIN[ch])
                    tok_folded = True
                else:
                    chars.append(ch)
            any_folded = any_folded or tok_folded
            folded_tokens.append("".join(chars))
        else:
            folded_tokens.append(tok)
    return " ".join(folded_tokens), any_folded


def _tamil_to_latin_variants(text: str) -> list[str]:
    """Transliterate Tamil text into primary and voiced/romanized Latin variants."""
    # Pre-normalize Tamil alveolar/retroflex letters that indic_transliteration
    # sometimes leaves untransliterated or maps to aspirated Devanagari forms.
    pre = unicodedata.normalize("NFC", text)
    pre = pre.replace("ன்", "ன்").replace("ன", "ந").replace("ற", "ர")
    itrans = indic_transliterate(pre, sanscript.TAMIL, sanscript.ITRANS)
    # Clean any remaining Tamil codepoints
    itrans = (
        itrans.replace("ன", "n")
        .replace("ற", "r")
        .replace("ழ", "zh")
        .replace("ள", "l")
        .replace("\u0bcd", "")
    )
    base = itrans.lower()
    # Clean ITRANS artifacts for Tamil stops/sibilants: jh->s/ch, gh->k/g
    base_clean = base.replace("jh", "s").replace("gh", "k")
    variants = {
        base,
        base_clean,
        base_clean.replace("iru", "ri"),
        base_clean.replace("iru", "ri").replace("s", "ch"),
        base_clean.replace("k", "g"),
        base_clean.replace("ch", "s"),
        base_clean.replace("c", "s"),
        base_clean.replace("t", "d"),
        base_clean.replace("p", "b"),
        base_clean.replace("ai", "ay"),
        base_clean.replace("aa", "a"),
        base_clean.replace("ii", "i"),
        base_clean.replace("uu", "u"),
    }
    extra = set()
    for v in list(variants):
        extra.add(v.replace("sh", "s"))
        extra.add(v.replace("zh", "l"))
        extra.add(v.replace("rr", "tr"))
        extra.add(v.replace("ng", "n"))
        extra.add(v.replace("iru", "ri"))
        if v.endswith("a"):
            extra.add(v[:-1])
    cleaned = [normalize_name(v) for v in (variants | extra) if normalize_name(v)]
    # Prioritize clean sans-diacritic forms first
    ordered = sorted(dict.fromkeys(cleaned), key=lambda x: ("jh" in x or "gh" in x, len(x), x))
    return ordered


def _arabic_to_latin_variants(text: str) -> list[str]:
    """Transliterate Arabic text to Latin romanization variants."""
    cleaned = unicodedata.normalize("NFC", text.strip())
    # Handle common definite article ال (al-)
    out_chars = []
    for ch in cleaned:
        if ch in _ARABIC_TO_LATIN:
            out_chars.append(_ARABIC_TO_LATIN[ch])
        elif ch.isspace():
            out_chars.append(" ")
        elif ch.isalpha():
            out_chars.append(ch)
    primary = normalize_name("".join(out_chars))
    if not primary:
        return []

    variants = {
        primary,
        primary.replace("u", "o"),
        primary.replace("i", "e"),
        primary.replace("q", "k"),
        primary.replace("kh", "h"),
        primary.replace("dh", "z"),
        primary.replace("al ", "al-"),
        primary.replace("muhammad", "mohamed"),
        primary.replace("mhmd", "mohamed"),
        primary.replace("ahmd", "ahmed"),
    }
    # Consonant skeleton helps match Arabic names written without short vowels
    consonants = "".join(c for c in primary if c not in "aeiou" or c == " ")
    if consonants.strip():
        variants.add(consonants.strip())
    return sorted(dict.fromkeys(normalize_name(v) for v in variants if normalize_name(v)))


def _cyrillic_to_latin_variants(text: str) -> list[str]:
    """Transliterate Cyrillic text into BGN/GOST Latin variants."""
    lowered = unicodedata.normalize("NFC", text).casefold()
    primary_parts = [_CYRILLIC_DIGRAPHS_AND_CHARS.get(ch, ch) for ch in lowered]
    primary = normalize_name("".join(primary_parts))
    if not primary:
        return []
    variants = {
        primary,
        primary.replace("kh", "h"),
        primary.replace("ks", "x"),
        primary.replace("aleks", "alex"),
        primary.replace("ey", "ei"),
        primary.replace("iy", "y"),
        primary.replace("yu", "iu"),
        primary.replace("ya", "ia"),
        primary.replace("ye", "e"),
        primary.replace("v", "w"),
    }
    return sorted(dict.fromkeys(normalize_name(v) for v in variants if normalize_name(v)))


def _han_to_latin_variants(text: str) -> list[str]:
    """Transliterate Han characters into Pinyin syllables (spaced and joined)."""
    spaced_tokens: list[str] = []
    for ch in unicodedata.normalize("NFC", text):
        if ch in _HAN_PINYIN:
            spaced_tokens.append(_HAN_PINYIN[ch])
        elif ch.isspace():
            if spaced_tokens and spaced_tokens[-1] != " ":
                spaced_tokens.append(" ")
        elif classify_char_script(ch) == "Latin":
            spaced_tokens.append(ch.casefold())

    spaced = normalize_name(" ".join(t for t in spaced_tokens if t != " "))
    if not spaced:
        return []
    joined = normalize_name("".join(t for t in spaced_tokens if t != " "))
    variants = {spaced, joined}
    # If >=2 characters, also allow 1-char surname + joined given name (e.g. "zhang wei")
    parts = spaced.split()
    if len(parts) >= 2:
        variants.add(f"{parts[0]} {''.join(parts[1:])}")
        variants.add(f"{''.join(parts[1:])} {parts[0]}")
    # Standard Chinese phonetic transcription smoothing (e.g. er->r, fu->v, xia->sha)
    smoothed_tokens = []
    for p in parts:
        sp = p.replace("xia", "sha").replace("xi", "si").replace("fu", "v")
        if sp == "er":
            sp = "r"
        smoothed_tokens.append(sp)
    if smoothed_tokens:
        variants.add("".join(smoothed_tokens))
    return sorted(dict.fromkeys(v for v in variants if v))


@lru_cache(maxsize=4096)
def romanize_token(token: str) -> dict:
    """Return script and candidate Latin romanizations for a single normalized token."""
    folded, homoglyph = fold_mixed_confusables(token)
    script = detect_script_six(folded)

    if script == "Latin":
        norm = normalize_name(folded)
        return {
            "script": script,
            "romanized": norm,
            "candidates": [norm] if norm else [],
            "scheme": "homoglyph_folded" if homoglyph else "direct_latin",
            "homoglyph_detected": homoglyph,
        }
    if script == "Devanagari":
        res = generate_devanagari_latin_candidates(folded)
        cands = [normalize_name(c) for c in res["candidates"] if normalize_name(c)]
        return {
            "script": script,
            "romanized": normalize_name(res["transliterated_name"]) or (cands[0] if cands else folded),
            "candidates": list(dict.fromkeys(cands)),
            "scheme": "ITRANS",
            "homoglyph_detected": homoglyph,
        }
    if script == "Tamil":
        cands = _tamil_to_latin_variants(folded)
        return {
            "script": script,
            "romanized": cands[0] if cands else folded,
            "candidates": cands,
            "scheme": "Tamil_ITRANS_phonetic",
            "homoglyph_detected": homoglyph,
        }
    if script == "Arabic":
        cands = _arabic_to_latin_variants(folded)
        return {
            "script": script,
            "romanized": cands[0] if cands else folded,
            "candidates": cands,
            "scheme": "Arabic_ALA_LC_phonetic",
            "homoglyph_detected": homoglyph,
        }
    if script == "Cyrillic":
        cands = _cyrillic_to_latin_variants(folded)
        return {
            "script": script,
            "romanized": cands[0] if cands else folded,
            "candidates": cands,
            "scheme": "Cyrillic_BGN_PCGN",
            "homoglyph_detected": homoglyph,
        }
    if script == "Han":
        cands = _han_to_latin_variants(folded)
        return {
            "script": script,
            "romanized": cands[0] if cands else folded,
            "candidates": cands,
            "scheme": "Han_Pinyin",
            "homoglyph_detected": homoglyph,
        }

    norm = normalize_name(folded)
    return {
        "script": script,
        "romanized": norm,
        "candidates": [norm] if norm else [],
        "scheme": "raw_normalized",
        "homoglyph_detected": homoglyph,
    }


def romanize_name(name: str) -> dict:
    """Romanize an entire multi-part or mixed-script name across all 6 scripts."""
    folded, homoglyph = fold_mixed_confusables(name)
    norm = normalize_name(folded)
    script = detect_script_six(folded)
    tokens = norm.split()
    token_infos = [romanize_token(tok) for tok in tokens]
    romanized_tokens = [info["romanized"] for info in token_infos if info["romanized"]]
    return {
        "original": name,
        "folded": folded,
        "normalized": norm,
        "script": script,
        "homoglyph_detected": homoglyph,
        "tokens": token_infos,
        "romanized_full": " ".join(romanized_tokens),
    }


def phonetic_skeleton(latin_text: str) -> str:
    """Compute a coarse consonant-first phonetic skeleton for Latin/romanized text."""
    text = normalize_name(latin_text)
    if not text:
        return ""
    tokens_out: list[str] = []
    for tok in text.split():
        # Common digraph simplifications before consonant skeleton
        s = tok
        for src, dst in (
            ("ph", "f"),
            ("kh", "k"),
            ("gh", "g"),
            ("sh", "s"),
            ("ch", "c"),
            ("zh", "z"),
            ("th", "t"),
            ("dh", "d"),
            ("ee", "i"),
            ("oo", "u"),
            ("aa", "a"),
            ("ou", "u"),
            ("ck", "k"),
            ("qu", "k"),
            ("q", "k"),
            ("w", "v"),
            ("y", "i"),
            ("z", "s"),
        ):
            s = s.replace(src, dst)
        # Collapse consecutive duplicate characters
        dedup: list[str] = []
        for ch in s:
            if not dedup or dedup[-1] != ch:
                dedup.append(ch)
        s = "".join(dedup)
        # Keep leading character + non-vowel consonants (preserves Arabic/Indic skeletons)
        if len(s) > 1:
            head = s[0]
            tail = "".join(c for c in s[1:] if c not in "aeiouh")
            s = head + tail
        tokens_out.append(s)
    return " ".join(tokens_out)
