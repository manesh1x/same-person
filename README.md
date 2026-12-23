![same-person](docs/header.png)

[![tests](https://github.com/manesh1x/same-person/actions/workflows/test.yml/badge.svg)](https://github.com/manesh1x/same-person/actions/workflows/test.yml)

Liz O'Neil and Elizabeth ONeil have the same phone number and birthdays one digit apart. Are they one person? This finds records that belong together when there is no shared ID, and it learns how without any labeled examples.

**[Try it: compare two records and see why they match](https://manesh1x.github.io/same-person/)**

## Results

On 3,347 made-up records with typos, nicknames, swapped dates, new phone numbers and blanks:

| | Precision | Recall | F1 |
|---|---|---|---|
| Exact name and birthday | 100% | 48% | 0.65 |
| same-person | 91% | 95% | 0.93 |

It finds twice as many true matches, and about 1 in 11 of the matches it makes is wrong. For a job where a wrong merge is costly, raise `--threshold`.

## Run it

Plain Python, nothing to install.

```bash
python -m same_person demo
python -m same_person people.csv > grouped.csv
python -m same_person page                       # the page linked above
```

The file needs the columns `id, first, last, birth, phone, email, city`. Birthdays are `YYYY-MM-DD`.

## How it works

```mermaid
flowchart LR
    A[Records] --> B[Block<br/>5.6M pairs to 5,100]
    B --> C[Compare<br/>field by field]
    C --> D[Weigh<br/>learned, no labels]
    D --> E[Group<br/>into people]
```

1. **Block.** Only compare records that share something cheap to look up, such as a phone number or a last name that sounds alike plus a birth year. That cuts 5.6 million pairs to about 5,100.
2. **Compare.** Mark each field as same, close, different or missing. Names use Jaro-Winkler similarity, Soundex and a nickname list.
3. **Weigh.** Learn what each field is worth with the Fellegi-Sunter model and expectation-maximization. It guesses which pairs match, re-counts, and repeats.
4. **Group.** Join the matches with union-find.

Here is what it learned, in powers of two:

```
            same   close  different
first       +0.6    +2.0       -2.3
last        -0.1    +0.5       -0.7
birth       +7.8    +1.2       -4.4
phone       +8.8    +0.9       -1.9
```

A matching last name is worth almost nothing, which looks wrong at first. The reason is step 1: many pairs were picked for comparison because their last names sound alike, so agreeing on it is not news by then.

## Limits

- The model treats fields as independent, but someone who moves often changes city and phone together.
- Relatives who share a phone number are the hardest case. In the demo they cause 162 of the 172 wrong pairs.
- Grouping is a chain. If A matches B and B matches C, all three join, even if A and C look different.

## Tests

```bash
pip install -e ".[dev]"
pytest
```

String functions are checked against published examples. Every person in this repo is invented. Built with Claude as a coding assistant.
