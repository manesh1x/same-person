"""Invent people, then invent the messy ways their details get typed in. Nothing here is real."""

import random
from dataclasses import replace

from .match import Record
from .text import NICKNAMES

FIRST = """james mary robert patricia john jennifer michael linda william elizabeth david barbara richard susan joseph
jessica thomas sarah charles karen christopher lisa daniel nancy matthew sandra anthony ashley mark emily donald kimberly
steven donna andrew michelle paul carol joshua amanda kenneth melissa kevin deborah brian stephanie george rebecca
priya arjun wei mei carlos lucia omar fatima nicholas samuel katherine alexander""".split()
LAST = """smith johnson williams brown jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson
anderson thomas taylor moore jackson martin lee perez thompson white harris sanchez clark ramirez lewis robinson walker
young allen king wright scott torres nguyen hill flores green adams nelson baker hall rivera campbell mitchell carter
roberts patel shah kim chen singh ali okafor reyes""".split()
CITIES = ["Frisco", "Plano", "McKinney", "Allen", "Prosper", "Little Elm", "The Colony", "Celina"]
SHORT = {full: [n for n, f in NICKNAMES.items() if f == full] for full in set(NICKNAMES.values())}


def typo(rng, word):
    if len(word) < 3:
        return word
    i = rng.randrange(len(word) - 1)
    swap = word[:i] + word[i + 1] + word[i] + word[i + 2 :]
    return rng.choice([swap, word[:i] + word[i + 1 :], word[:i] + rng.choice("aeiorstln") + word[i + 1 :]])


def mess_up(rng, r: Record) -> Record:
    """A second entry for the same person, with a few realistic mistakes."""
    c = {}
    if r.first in SHORT and rng.random() < 0.4:
        c["first"] = rng.choice(SHORT[r.first])
    elif rng.random() < 0.12:
        c["first"] = typo(rng, r.first)
    if rng.random() < 0.18:
        c["last"] = typo(rng, r.last)
    if rng.random() < 0.10:
        y, m, d = r.birth.split("-")
        c["birth"] = f"{y}-{d}-{m}" if int(d) <= 12 else f"{y}-{m}-{rng.randint(1, 28):02d}"
    if rng.random() < 0.25:
        c["phone"] = f"555{rng.randrange(10**7):07d}"
    if rng.random() < 0.30:
        c["email"] = f"{r.last}{rng.randrange(1000)}@example.org"
    if rng.random() < 0.10:
        c["city"] = rng.choice(CITIES)
    for field in ("birth", "phone", "email", "city"):
        if rng.random() < 0.12:
            c[field] = ""
    return replace(r, **c)


def make(people: int = 2000, seed: int = 0):
    """Returns (records, owner), where owner[i] says which real person record i belongs to."""
    rng = random.Random(seed)
    rows = []
    for p in range(people):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        birth = f"{rng.randint(1945, 2009)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        email = f"{first}.{last}{rng.randrange(100)}@example.com"
        base = Record("", first, last, birth, f"555{rng.randrange(10**7):07d}", email, rng.choice(CITIES))
        rows.append((base, p))
        rows += [(mess_up(rng, base), p) for _ in range(rng.choices([0, 1, 2, 3], [60, 25, 10, 5])[0])]
        if rng.random() < 0.05:  # a relative at the same number, who must stay separate
            twin = replace(base, first=rng.choice(FIRST), birth=f"{rng.randint(1945, 2009)}-{birth[5:]}", email="")
            if twin.first != base.first:
                rows.append((twin, people + p))
    rng.shuffle(rows)
    return [replace(r, id=f"R{i:05d}") for i, (r, _) in enumerate(rows)], [p for _, p in rows]
