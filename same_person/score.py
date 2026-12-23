"""Compare the groups found with the truth, counting pairs of records."""

from collections import Counter
from itertools import combinations


def pairwise(people: list[list[int]], owner: list[int]) -> dict:
    found = {tuple(sorted(p)) for group in people for p in combinations(group, 2)}
    right = sum(owner[a] == owner[b] for a, b in found)
    real = sum(n * (n - 1) // 2 for n in Counter(owner).values())
    precision = right / len(found) if found else 1.0
    recall = right / real if real else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "real_pairs": real, "found_pairs": len(found)}


def exact_match_baseline(records) -> list[list[int]]:
    """What a spreadsheet's "remove duplicates" on name and birthday would do."""
    groups = {}
    for i, r in enumerate(records):
        key = (r.first.lower(), r.last.lower(), r.birth) if r.birth else i
        groups.setdefault(key, []).append(i)
    return list(groups.values())
