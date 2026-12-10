"""Lightweight explainable local RAG retriever for Software Architecture Knowledge Base."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Iterable

from app.schemas import KnowledgeItem

KB_PATH = Path(__file__).resolve().parent / "kb_data.json"


def _tokenize(text: str) -> list[str]:
    """Extract English tokens and Chinese character bigrams/unigrams for lightweight matching."""
    text = text.lower()
    en_tokens = re.findall(r"[a-z0-9_+#-]{2,}", text)
    zh_chunks = re.findall(r"[\u4e00-\u9fff]+", text)
    zh_tokens: list[str] = []
    for chunk in zh_chunks:
        if len(chunk) <= 2:
            zh_tokens.append(chunk)
        else:
            # Add bigrams + whole chunk for accurate Chinese technical phrase matching
            zh_tokens.append(chunk)
            for i in range(len(chunk) - 1):
                zh_tokens.append(chunk[i : i + 2])
    return en_tokens + zh_tokens


class ArchitectureKnowledgeRetriever:
    """In-memory weighted tag + TF-IDF retriever over curated software architecture knowledge."""

    def __init__(self, kb_path: Path = KB_PATH) -> None:
        raw = json.loads(kb_path.read_text(encoding="utf-8"))
        self.items: list[dict] = raw
        self._doc_tokens: list[list[str]] = []
        self._idf: dict[str, float] = {}
        self._build_index()

    def _build_index(self) -> None:
        df: dict[str, int] = {}
        n_docs = len(self.items)
        for item in self.items:
            combined = " ".join(
                [
                    item["title"],
                    item["category"],
                    item["summary"],
                    item["when_to_use"],
                    item["tradeoffs"],
                    " ".join(item["tags"]),
                ]
            )
            tokens = _tokenize(combined)
            self._doc_tokens.append(tokens)
            for tok in set(tokens):
                df[tok] = df.get(tok, 0) + 1
        self._idf = {
            tok: math.log((n_docs + 1) / (freq + 1)) + 1.0 for tok, freq in df.items()
        }

    def list_all(self, category: str | None = None, query: str | None = None) -> list[KnowledgeItem]:
        results: list[KnowledgeItem] = []
        q = (query or "").strip().lower()
        for item in self.items:
            if category and category != "全部" and item["category"] != category:
                continue
            if q:
                haystack = (
                    item["title"]
                    + item["summary"]
                    + item["when_to_use"]
                    + item["tradeoffs"]
                    + " ".join(item["tags"])
                ).lower()
                if q not in haystack:
                    continue
            results.append(KnowledgeItem(**item, relevance_score=1.0))
        return results

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        extra_keywords: Iterable[str] | None = None,
    ) -> list[KnowledgeItem]:
        full_query = query
        if extra_keywords:
            full_query += " " + " ".join(extra_keywords)
        q_lower = full_query.lower()
        q_tokens = set(_tokenize(full_query))

        scored: list[tuple[float, dict]] = []
        for idx, item in enumerate(self.items):
            doc_tokens = set(self._doc_tokens[idx])
            overlap = q_tokens & doc_tokens
            tfidf_score = sum(self._idf.get(tok, 1.0) for tok in overlap)

            # High-precision bonus for exact tag matches in user text
            tag_bonus = 0.0
            for tag in item["tags"]:
                if tag.lower() in q_lower:
                    tag_bonus += 3.5

            total = tfidf_score + tag_bonus
            scored.append((total, item))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        max_score = scored[0][0] if scored and scored[0][0] > 0 else 1.0

        top_items: list[KnowledgeItem] = []
        for raw_score, item in scored[:top_k]:
            norm = round(min(0.99, max(0.35, raw_score / max_score)), 2) if raw_score > 0 else 0.35
            top_items.append(KnowledgeItem(**item, relevance_score=norm))
        return top_items

    def format_for_prompt(self, items: list[KnowledgeItem]) -> str:
        blocks: list[str] = []
        for it in items:
            blocks.append(
                f"[{it.id} | {it.category}] {it.title}\n"
                f"- 概述: {it.summary}\n"
                f"- 适用场景: {it.when_to_use}\n"
                f"- 权衡点: {it.tradeoffs}"
            )
        return "\n\n".join(blocks)


retriever = ArchitectureKnowledgeRetriever()
