"""Motor de similaridade olfativa baseado em TF-IDF ponderado + similaridade de cosseno."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _slug_token(prefix: str, value: str) -> str:
    clean = "_".join(value.strip().lower().split())
    return f"{prefix}_{clean}"


def _build_document(perfume: dict[str, Any]) -> str:
    tokens: list[str] = []

    # Acordes / caráter (peso alto: definem a impressão geral)
    for ch in perfume.get("character", []):
        tok = _slug_token("char", ch)
        tokens.extend([tok] * 3)

    # Famílias olfativas
    if perfume.get("family"):
        tokens.extend([_slug_token("fam", perfume["family"])] * 2)
    if perfume.get("secondary_family"):
        tokens.append(_slug_token("fam", perfume["secondary_family"]))

    # Pirâmide olfativa ponderada (com fallback seguro para perfumes sem pirâmide)
    if perfume.get("has_pyramid"):
        for n in perfume.get("base_notes", []):
            tokens.extend([_slug_token("note", n)] * 3)
        for n in perfume.get("heart_notes", []):
            tokens.extend([_slug_token("note", n)] * 2)
        for n in perfume.get("top_notes", []):
            tokens.append(_slug_token("note", n))
    else:
        for n in perfume.get("notes", []):
            tokens.extend([_slug_token("note", n)] * 2)

    return " ".join(tokens)


class PerfumeEngine:
    def __init__(self, data_path: Path) -> None:
        with data_path.open("r", encoding="utf-8") as f:
            payload = json.load(f)

        self.stats: dict[str, Any] = payload["stats"]
        self.perfumes: list[dict[str, Any]] = payload["perfumes"]
        self.by_id: dict[str, int] = {p["id"]: i for i, p in enumerate(self.perfumes)}

        docs = [_build_document(p) for p in self.perfumes]
        self.vectorizer = TfidfVectorizer(token_pattern=r"[^\s]+")
        self.matrix = self.vectorizer.fit_transform(docs)

        # Catálogos auxiliares para filtros
        self.families = sorted({p["family_pt"] for p in self.perfumes if p.get("family_pt")})
        self.houses = sorted({p["house"] for p in self.perfumes if p.get("house")})
        self.characters = sorted({c for p in self.perfumes for c in p.get("character_pt", [])})

    def search(
        self,
        q: str | None = None,
        family: str | None = None,
        character: str | None = None,
        house: str | None = None,
        season: str | None = None,
        time_of_day: str | None = None,
        only_brazilian: bool = False,
        limit: int = 24,
        offset: int = 0,
    ) -> dict[str, Any]:
        results = self.perfumes

        if only_brazilian:
            results = [p for p in results if p.get("is_brazilian")]

        if q and q.strip():
            term = q.strip().lower()
            results = [
                p
                for p in results
                if term in p["name"].lower()
                or term in p["house"].lower()
                or term in p["family_pt"].lower()
                or any(term in n.lower() for n in p["notes"])
                or any(term in n.lower() for n in p.get("notes_pt", []))
                or any(term in c.lower() for c in p["character_pt"])
                or any(term in c.lower() for c in p["character"])
            ]

        if family and family.strip():
            fam = family.strip().lower()
            results = [
                p
                for p in results
                if p["family_pt"].lower() == fam or p["family"].lower() == fam
            ]

        if character and character.strip():
            ch = character.strip().lower()
            results = [
                p
                for p in results
                if any(c.lower() == ch for c in p["character_pt"])
                or any(c.lower() == ch for c in p["character"])
            ]

        if house and house.strip():
            h = house.strip().lower()
            results = [p for p in results if p["house"].lower() == h]

        if season and season.strip():
            s = season.strip().lower()
            results = [
                p
                for p in results
                if any(x.lower() == s for x in p["seasons_pt"])
                or any(x.lower() == s for x in p["seasons"])
            ]

        if time_of_day and time_of_day.strip():
            t = time_of_day.strip().lower()
            results = [
                p
                for p in results
                if any(x.lower() == t for x in p["times_of_day_pt"])
                or any(x.lower() == t for x in p["times_of_day"])
            ]

        total = len(results)
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": results[offset : offset + limit],
        }

    def get_by_id(self, perfume_id: str) -> dict[str, Any] | None:
        idx = self.by_id.get(perfume_id)
        if idx is None:
            return None
        return self.perfumes[idx]

    def _explain_match(self, source: dict[str, Any], target: dict[str, Any]) -> dict[str, Any]:
        src_list = source.get("notes_pt") or source["notes"]
        tgt_list = target.get("notes_pt") or target["notes"]
        src_notes = {n.lower(): n for n in src_list}
        tgt_notes = {n.lower(): n for n in tgt_list}
        shared_notes = [src_notes[k] for k in src_notes if k in tgt_notes]

        src_chars = {c.lower(): c for c in source["character_pt"]}
        tgt_chars = {c.lower(): c for c in target["character_pt"]}
        shared_chars = [src_chars[k] for k in src_chars if k in tgt_chars]

        parts: list[str] = []
        if shared_notes:
            preview = ", ".join(shared_notes[:3])
            parts.append(f"{len(shared_notes)} nota(s) em comum ({preview})")
        if shared_chars:
            parts.append(f"perfil {' / '.join(shared_chars[:2])}")
        if source["family_pt"] == target["family_pt"]:
            parts.append(f"mesma família ({source['family_pt']})")

        return {
            "shared_notes": shared_notes,
            "shared_characters": shared_chars,
            "reason": " • ".join(parts) if parts else "Perfil olfativo próximo",
        }

    def get_similar(self, perfume_id: str, limit: int = 8) -> list[dict[str, Any]]:
        idx = self.by_id.get(perfume_id)
        if idx is None:
            return []

        sims = cosine_similarity(self.matrix[idx], self.matrix).ravel()
        sims[idx] = -1.0  # excluir o próprio perfume

        top_indices = np.argsort(sims)[::-1][:limit]
        source = self.perfumes[idx]
        matches: list[dict[str, Any]] = []

        for i in top_indices:
            score = float(sims[i])
            if score <= 0:
                continue
            target = self.perfumes[int(i)]
            explanation = self._explain_match(source, target)
            matches.append(
                {
                    "perfume": target,
                    "similarity": round(score * 100, 1),
                    **explanation,
                }
            )
        return matches

    def compare(self, id_a: str, id_b: str) -> dict[str, Any] | None:
        idx_a = self.by_id.get(id_a)
        idx_b = self.by_id.get(id_b)
        if idx_a is None or idx_b is None:
            return None

        a = self.perfumes[idx_a]
        b = self.perfumes[idx_b]
        score = float(cosine_similarity(self.matrix[idx_a], self.matrix[idx_b])[0, 0])

        notes_a = a.get("notes_pt") or a["notes"]
        notes_b = b.get("notes_pt") or b["notes"]
        map_a = {n.lower(): n for n in notes_a}
        map_b = {n.lower(): n for n in notes_b}

        shared_notes = [map_a[k] for k in map_a if k in map_b]
        only_a = [map_a[k] for k in map_a if k not in map_b]
        only_b = [map_b[k] for k in map_b if k not in map_a]

        chars_a = {c.lower(): c for c in a["character_pt"]}
        chars_b = {c.lower(): c for c in b["character_pt"]}
        shared_chars = [chars_a[k] for k in chars_a if k in chars_b]

        price_a = a.get("price_avg_brl") or 0
        price_b = b.get("price_avg_brl") or 0
        price_diff = abs(price_a - price_b)
        cheaper = a["name"] if price_a < price_b else (b["name"] if price_b < price_a else None)

        return {
            "a": a,
            "b": b,
            "similarity": round(score * 100, 1),
            "shared_notes": shared_notes,
            "only_a_notes": only_a,
            "only_b_notes": only_b,
            "shared_characters": shared_chars,
            "price_diff_brl": price_diff,
            "cheaper_name": cheaper,
        }

    def recommend_from_shelf(self, perfume_ids: list[str], limit: int = 10) -> list[dict[str, Any]]:
        valid_indices = [self.by_id[pid] for pid in perfume_ids if pid in self.by_id]
        if not valid_indices:
            return []

        profile_vec = np.asarray(self.matrix[valid_indices].mean(axis=0))
        sims = cosine_similarity(profile_vec, self.matrix).ravel()
        for idx in valid_indices:
            sims[idx] = -1.0

        top_indices = np.argsort(sims)[::-1][:limit]
        shelf_perfumes = [self.perfumes[i] for i in valid_indices]
        recs: list[dict[str, Any]] = []

        for i in top_indices:
            score = float(sims[i])
            if score <= 0:
                continue
            target = self.perfumes[int(i)]
            # Identificar qual perfume da prateleira mais puxou esta recomendação
            best_source = max(
                shelf_perfumes,
                key=lambda s: float(cosine_similarity(self.matrix[self.by_id[s["id"]]], self.matrix[int(i)])[0, 0]),
            )
            explanation = self._explain_match(best_source, target)
            recs.append(
                {
                    "perfume": target,
                    "similarity": round(score * 100, 1),
                    "closest_in_shelf": {"id": best_source["id"], "name": best_source["name"]},
                    **explanation,
                }
            )
        return recs
