"""Text utilities used by mock generation and the scoring engine."""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from typing import Iterable

_CJK = re.compile(r"[\u4e00-\u9fff]")
_WORD = re.compile(r"[a-zA-Z0-9]+")
_PRICE = re.compile(r"(?:¥|￥)?\s*(\d+(?:\.\d+)?)\s*元?")


def stable_int(seed: str, modulo: int) -> int:
    if modulo <= 0:
        return 0
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:12], 16) % modulo


def stable_pick(items: list, seed: str):
    if not items:
        return None
    return items[stable_int(seed, len(items))]


def seeded_shuffle(items: list, seed: str) -> list:
    decorated = [(stable_int(f"{seed}:{i}:{str(item)}", 10_000), item) for i, item in enumerate(items)]
    return [item for _, item in sorted(decorated, key=lambda pair: pair[0])]


def bigrams(text: str) -> list[str]:
    """Chinese character bi-grams plus latin tokens; deterministic and language aware."""
    clean = re.sub(r"\s+", "", text or "")
    grams: list[str] = []
    for i in range(len(clean) - 1):
        pair = clean[i : i + 2]
        if _CJK.search(pair):
            grams.append(pair)
    grams.extend(token.lower() for token in _WORD.findall(text or ""))
    return grams


def distinct_ngram_ratio(texts: Iterable[str]) -> float:
    all_grams: list[str] = []
    for text in texts:
        all_grams.extend(bigrams(text))
    if not all_grams:
        return 0.0
    return len(set(all_grams)) / len(all_grams)


def jaccard(a: str, b: str) -> float:
    ga, gb = set(bigrams(a)), set(bigrams(b))
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / len(ga | gb)


def avg_pairwise_jaccard(texts: list[str]) -> float:
    if len(texts) < 2:
        return 0.0
    scores = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            scores.append(jaccard(texts[i], texts[j]))
    return round(sum(scores) / len(scores), 4) if scores else 0.0


def repeated_bigrams(texts: list[str], top: int = 6) -> list[dict]:
    counter: Counter[str] = Counter()
    for text in texts:
        counter.update(bigrams(text))
    return [{"gram": gram, "count": count} for gram, count in counter.most_common(top) if count > 1]


def extract_price_mentions(text: str) -> list[float]:
    values = []
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*元", text or ""):
        try:
            values.append(float(match.group(1)))
        except ValueError:
            continue
    return values


def clip(text: str, limit: int = 120) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def keywords(text: str, limit: int = 12) -> list[str]:
    """Cheap keyword extraction for evidence highlighting."""
    tokens = [token for token in _WORD.findall(text or "") if len(token) > 1]
    grams = bigrams(text)
    counter = Counter(grams)
    return [gram for gram, _ in counter.most_common(limit)] or tokens[:limit]


def overlap_ratio(needles: Iterable[str], haystack: str) -> float:
    needles = [needle for needle in needles if needle]
    if not needles:
        return 0.0
    hits = sum(1 for needle in needles if needle in haystack)
    return hits / len(needles)


def count_words(text: str) -> int:
    cjk_count = len(_CJK.findall(text or ""))
    latin_count = len(_WORD.findall(text or ""))
    return cjk_count + latin_count
