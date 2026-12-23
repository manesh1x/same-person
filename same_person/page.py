"""Write the page where you can compare two records by hand."""

import json
from pathlib import Path

from .demo import make
from .match import FIELDS, resolve
from .text import NICKNAMES

EXAMPLES = [
    {
        "name": "Nickname and a typo",
        "a": ["Elizabeth", "O'Neil", "1990-04-07", "(555) 123-4567", "liz.oneil@example.com", "Plano"],
        "b": ["Liz", "ONeil", "1990-04-08", "555.123.4567", "", "Plano"],
    },
    {
        "name": "Moved and changed numbers",
        "a": ["Arjun", "Patel", "1988-11-02", "5550102233", "arjun.patel@example.com", "Frisco"],
        "b": ["Arjun", "Patel", "1988-11-02", "5559876541", "apatel88@example.org", "Celina"],
    },
    {
        "name": "Two relatives, one phone",
        "a": ["Maria", "Reyes", "1971-06-19", "5554447788", "", "Allen"],
        "b": ["Carlos", "Reyes", "1999-02-03", "5554447788", "", "Allen"],
    },
    {
        "name": "Same common name",
        "a": ["James", "Smith", "1962-01-15", "5551110000", "jsmith@example.com", "Prosper"],
        "b": ["James", "Smith", "1994-08-27", "5552223333", "james.s@example.org", "McKinney"],
    },
]


def write(path: Path) -> None:
    matcher = resolve(make()[0]).matcher
    blank = [None] * len(FIELDS)
    points = [[matcher.evidence([*blank[:i], v, *blank[i + 1 :]])[f] for v in (0, 1, 2)] for i, f in enumerate(FIELDS)]
    data = {"fields": FIELDS, "prior": matcher.prior, "points": points, "nicknames": NICKNAMES, "examples": EXAMPLES}
    template = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(template.replace("/*DATA*/null", json.dumps(data).replace("<", "\\u003c")), encoding="utf-8")
