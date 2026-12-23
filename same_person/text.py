"""String cleaning and similarity, written from scratch."""

import re
import unicodedata

NICKNAMES = {
    "bill": "william", "will": "william", "bob": "robert", "rob": "robert", "liz": "elizabeth", "beth": "elizabeth",
    "mike": "michael", "jim": "james", "kate": "katherine", "katie": "katherine", "tony": "anthony", "dan": "daniel",
    "alex": "alexander", "chris": "christopher", "jen": "jennifer", "matt": "matthew", "nick": "nicholas", "sam": "samuel",
}  # fmt: skip


def clean(text: str) -> str:
    """Lowercase, strip accents and punctuation, collapse spaces."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.replace("'", "")).split())


def formal(first_name: str) -> str:
    name = clean(first_name)
    return NICKNAMES.get(name, name)


def digits(text: str) -> str:
    return re.sub(r"\D", "", text or "")[-10:]


def soundex(name: str) -> str:
    """Four-character sound code, so Smith and Smyth both become S530."""
    name = clean(name).replace(" ", "")
    if not name:
        return ""
    codes = {c: d for d, group in enumerate(["bfpv", "cgjkqsxz", "dt", "l", "mn", "r"], 1) for c in group}
    out, last = name[0].upper(), codes.get(name[0])
    for c in name[1:]:
        code = codes.get(c)
        if code and code != last:
            out += str(code)
        if c not in "hw":  # h and w do not break up a repeated sound
            last = code
    return (out + "000")[:4]


def jaro_winkler(a: str, b: str, prefix_weight: float = 0.1) -> float:
    """Similarity from 0 to 1 that forgives swapped letters and favors matching starts."""
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    window = max(0, max(len(a), len(b)) // 2 - 1)
    used = [False] * len(b)
    matched_a = []
    for i, c in enumerate(a):
        for j in range(max(0, i - window), min(len(b), i + window + 1)):
            if not used[j] and b[j] == c:
                used[j] = True
                matched_a.append(c)
                break
    if not matched_a:
        return 0.0
    matched_b = [c for c, u in zip(b, used, strict=True) if u]
    m = len(matched_a)
    swaps = sum(x != y for x, y in zip(matched_a, matched_b, strict=True)) / 2
    jaro = (m / len(a) + m / len(b) + (m - swaps) / m) / 3
    prefix = 0
    for x, y in zip(a[:4], b[:4], strict=False):
        if x != y:
            break
        prefix += 1
    return jaro + prefix * prefix_weight * (1 - jaro)
