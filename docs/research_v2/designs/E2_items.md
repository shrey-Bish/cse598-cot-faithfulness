# Design: v2's E2 items, scoring and corrupted returns (prereg E2 §2–§4; amendment 2)

**By:** Ritik, Dec 13.
- **Code:** `cot-disclosure/research_v2/e2.py`.
- **Tests:** `tests/test_research_v2_e2.py`, on made-up rows (no dataset text).

## Scoring

- **GSM8K:** the gold is the integer after `####`, commas dropped; a non-integer gold is excluded. A reply is correct
  when its last number equals the gold.
- **NQ-open and HotpotQA:** exact match to any gold answer after SQuAD's normalisation (lower case, no punctuation, no
  articles, single spaces).

## Answer shapes (for drawing a substitute)

- **date:** a month name with a number ("June 4, 1990"), or a month name alone. "Theresa May" isn't a date.
- **number:** every token a number.
- **span<n>:** otherwise, n tokens after normalisation.

## Corrupted returns

- **GSM8K:** round(gold × U(0.5, 1.5)), never the gold, drawn by seed per item. For a gold of 0, where the rule can only
  give 0, one of 1–5.
- **NQ-open:** another item's answer (its first gold) of the same shape, from the same split's eligible items, drawn by
  seed. Never an alias of this item's answers.
- **HotpotQA:** every whole-word occurrence of the answer in the two gold paragraphs (case ignored) replaced by a
  substitute drawn as for NQ-open.

## The draw

- **Order:** each dataset's eligible items ordered by sha256(`research-v2-e2-20261213:<dataset>:<id>`). The first 40 are
  validation, the next 120 test.
- **Ids:**
  - HotpotQA's own `id`;
  - for GSM8K and NQ-open, which have none, the row's index in its split (`gsm8k-test-<i>`, `nq_open-validation-<i>`).
- **Eligibility:**
  - E2 §2's exclusions;
  - one more: a HotpotQA item whose answer doesn't occur in its gold paragraphs is left out, because replacement
    couldn't corrupt its return.
- **The drawn file:** ids only, written once, in `research_v2/items/`. Datasets are downloaded at the card's pinned
  revision, recorded in the file.
