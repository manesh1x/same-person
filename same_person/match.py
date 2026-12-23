"""Score pairs of records and group the ones that match.

1. Block: only compare records that share something cheap to look up.
2. Compare: turn each pair into agreement levels, one per field.
3. Weigh: learn how much each level is worth, with no labeled examples (Fellegi-Sunter + EM).
4. Cluster: join matched pairs into people with union-find.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations

from .text import clean, digits, formal, jaro_winkler, soundex


@dataclass(frozen=True)
class Record:
    id: str
    first: str
    last: str
    birth: str  # YYYY-MM-DD, or blank
    phone: str
    email: str
    city: str


FIELDS = ("first", "last", "birth", "phone", "email", "city")


def block_keys(r: Record) -> set[tuple]:
    """Several keys, so one typo cannot hide a match from every one of them."""
    keys = set()
    if r.last and r.birth:
        keys.add(("sound+year", soundex(r.last), r.birth[:4]))
    if r.first and r.birth:
        keys.add(("first+birth", formal(r.first)[:3], r.birth))
    if len(digits(r.phone)) == 10:
        keys.add(("phone", digits(r.phone)))
    if r.email:
        keys.add(("email", r.email.strip().lower()))
    if r.first and r.last:
        keys.add(("name", formal(r.first)[:4], soundex(r.last)))
    return keys


def candidate_pairs(records: list[Record], biggest_block: int = 200) -> set[tuple[int, int]]:
    blocks = defaultdict(list)
    for i, r in enumerate(records):
        for key in block_keys(r):
            blocks[key].append(i)
    return {pair for members in blocks.values() if len(members) <= biggest_block for pair in combinations(members, 2)}


def level(field: str, a: Record, b: Record) -> int | None:
    """2 = same, 1 = close, 0 = different, None = missing, which counts as no evidence either way."""
    x, y = getattr(a, field), getattr(b, field)
    if not x or not y:
        return None
    if field == "phone":
        x, y = digits(x), digits(y)
        return 2 if x == y else 1 if x[-7:] == y[-7:] else 0
    if field == "birth":
        if x == y:
            return 2
        return 1 if sum(p == q for p, q in zip(x.split("-"), y.split("-"), strict=False)) == 2 else 0
    if field == "email":
        x, y = x.strip().lower(), y.strip().lower()
        return 2 if x == y else 1 if x.split("@")[0] == y.split("@")[0] else 0
    x, y = (formal(x), formal(y)) if field == "first" else (clean(x), clean(y))
    return 2 if x == y else 1 if jaro_winkler(x, y) >= 0.88 else 0


class Matcher:
    """Learns m = P(level | same person) and u = P(level | different people) for each field."""

    def fit(self, patterns: list[tuple], rounds: int = 60):
        counts = Counter(patterns)
        n = sum(counts.values())
        self.prior = 0.2
        self.m = [[0.05, 0.15, 0.80] for _ in FIELDS]
        self.u = [[0.80, 0.15, 0.05] for _ in FIELDS]
        for _ in range(rounds):
            # Expectation: how likely is each pattern to be a match, given current beliefs?
            belief = {p: self.probability(p) for p in counts}
            # Maximization: re-count the levels, weighted by that belief.
            for f in range(len(FIELDS)):
                same, different = [0.5] * 3, [0.5] * 3  # small head start so nothing hits zero
                for p, c in counts.items():
                    if p[f] is not None:
                        same[p[f]] += c * belief[p]
                        different[p[f]] += c * (1 - belief[p])
                self.m[f] = [s / sum(same) for s in same]
                self.u[f] = [d / sum(different) for d in different]
            self.prior = min(0.95, max(1e-4, sum(c * belief[p] for p, c in counts.items()) / n))
        return self

    def evidence(self, pattern) -> dict[str, float]:
        """Points for or against a match from each field, in powers of two."""
        return {f: math.log2(self.m[i][v] / self.u[i][v]) for i, (f, v) in enumerate(zip(FIELDS, pattern, strict=True)) if v is not None}

    def probability(self, pattern) -> float:
        total = math.log2(self.prior / (1 - self.prior)) + sum(self.evidence(pattern).values())
        return 1 / (1 + 2 ** -max(-60, min(60, total)))


def cluster(size: int, links) -> list[list[int]]:
    """Group linked records with union-find."""
    parent = list(range(size))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in links:
        parent[root(a)] = root(b)
    groups = defaultdict(list)
    for i in range(size):
        groups[root(i)].append(i)
    return list(groups.values())


@dataclass
class Result:
    people: list[list[int]]
    scores: dict[tuple[int, int], float]
    patterns: dict[tuple[int, int], tuple]
    matcher: Matcher


def resolve(records: list[Record], threshold: float = 0.9) -> Result:
    pairs = sorted(candidate_pairs(records))
    patterns = {(i, j): tuple(level(f, records[i], records[j]) for f in FIELDS) for i, j in pairs}
    matcher = Matcher().fit(list(patterns.values())) if patterns else Matcher()
    scores = {pair: matcher.probability(p) for pair, p in patterns.items()}
    links = [pair for pair, s in scores.items() if s >= threshold]
    return Result(cluster(len(records), links), scores, patterns, matcher)
