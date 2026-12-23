import csv
import subprocess
import sys
from dataclasses import replace

import pytest

from same_person.demo import make
from same_person.match import Record, candidate_pairs, cluster, level, resolve
from same_person.page import write
from same_person.score import exact_match_baseline, pairwise
from same_person.text import clean, digits, formal, jaro_winkler, soundex

ANA = Record("1", "Elizabeth", "O'Neil", "1990-04-07", "(555) 123-4567", "liz@example.com", "Plano")


@pytest.mark.parametrize("a, b, expected", [("martha", "marhta", 0.961), ("dwayne", "duane", 0.840), ("dixon", "dicksonx", 0.813)])
def test_jaro_winkler_matches_published_examples(a, b, expected):
    assert jaro_winkler(a, b) == pytest.approx(expected, abs=0.001)
    assert jaro_winkler(b, a) == pytest.approx(expected, abs=0.001)


@pytest.mark.parametrize("name, code", [("Robert", "R163"), ("Rupert", "R163"), ("Ashcraft", "A261"), ("Tymczak", "T522"), ("", "")])
def test_soundex_matches_published_examples(name, code):
    assert soundex(name) == code


def test_cleaning():
    assert clean("  José  O'Neil-Smith ") == "jose oneil smith"
    assert digits("+1 (555) 123-4567") == "5551234567"
    assert formal("Liz") == "elizabeth"


def test_levels_handle_nicknames_formats_and_blanks():
    other = replace(ANA, first="Liz", last="ONeil", birth="1990-07-04", phone="555.123.4567", email="", city="Allen")
    assert level("first", ANA, other) == 2
    assert level("last", ANA, other) == 2
    assert level("birth", ANA, other) == 0  # two of three parts moved
    assert level("birth", ANA, replace(ANA, birth="1990-04-08")) == 1
    assert level("phone", ANA, other) == 2
    assert level("email", ANA, other) is None
    assert level("city", ANA, other) == 0


def test_clusters_join_chains():
    assert sorted(map(sorted, cluster(5, [(0, 1), (1, 2)]))) == [[0, 1, 2], [3], [4]]


def test_pairwise_scoring_by_hand():
    s = pairwise([[0, 1, 2], [3]], owner=[7, 7, 8, 8])
    assert (s["found_pairs"], s["real_pairs"]) == (3, 2)
    assert s["precision"] == pytest.approx(1 / 3)
    assert s["recall"] == pytest.approx(1 / 2)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_beats_exact_matching_on_people_it_has_not_seen(seed):
    records, owner = make(people=1500, seed=seed)
    ours, simple = pairwise(resolve(records).people, owner), pairwise(exact_match_baseline(records), owner)
    assert ours["recall"] > 0.90
    assert ours["precision"] > 0.85
    assert ours["f1"] > simple["f1"] + 0.15


def test_blocking_skips_almost_everything_but_keeps_real_matches():
    records, owner = make(people=1500, seed=4)
    pairs = candidate_pairs(records)
    n = len(records)
    real = {(i, j) for i in range(n) for j in range(i + 1, n) if owner[i] == owner[j]}
    assert len(pairs) < 0.01 * n * (n - 1) / 2
    assert len(real & pairs) > 0.97 * len(real)


def test_records_with_nothing_in_common_stay_apart():
    a, b = ANA, Record("2", "Omar", "Shah", "1971-01-01", "5550000000", "omar@example.com", "Allen")
    assert len(resolve([a, b]).people) == 2
    assert resolve([]).people == []


def test_command_line_reads_a_file(tmp_path):
    records, _ = make(people=60, seed=5)
    path = tmp_path / "people.csv"
    with open(path, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["id", "first", "last", "birth", "phone", "email", "city"])
        out.writerows([r.id, r.first, r.last, r.birth, r.phone, r.email, r.city] for r in records)
    done = subprocess.run([sys.executable, "-m", "same_person", str(path)], capture_output=True, text=True, check=True)
    assert len(done.stdout.splitlines()) == len(records) + 1


def test_page_is_written(tmp_path):
    write(tmp_path / "index.html")
    page = (tmp_path / "index.html").read_text()
    assert "/*DATA*/null" not in page and "NaN" not in page
