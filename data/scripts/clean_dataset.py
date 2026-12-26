"""Pipeline de limpeza e enriquecimento do dataset de perfumes.

Lê data/raw/perfumes.csv (Scento CC BY 4.0) e gera data/processed/perfumes_clean.json
com:
- Normalização de listas (top_notes, heart_notes, base_notes, notes, character, seasons, times_of_day)
- Fallback seguro quando pirâmide (top/heart/base) está ausente (91 perfumes usam `notes` completo)
- Tipagem correta de `year` e `popularity_rank`
- Rótulos amigáveis de concentração e traduções PT-BR para famílias, acordes, estações e ocasiões
- Atributos visuais derivados para o motor 3D (cor do líquido, cor do vidro/tampa, silhueta do frasco)
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT_DIR / "raw" / "perfumes.csv"
PROCESSED_DIR = ROOT_DIR / "processed"
OUT_JSON = PROCESSED_DIR / "perfumes_clean.json"

CONCENTRATION_LABELS: dict[str, dict[str, str]] = {
    "eau-de-parfum": {"short": "EDP", "label": "Eau de Parfum"},
    "eau-de-toilette": {"short": "EDT", "label": "Eau de Toilette"},
    "extrait": {"short": "EXTRAIT", "label": "Extrait de Parfum"},
    "parfum": {"short": "PARFUM", "label": "Parfum"},
    "eau-de-cologne": {"short": "EDC", "label": "Eau de Cologne"},
    "elixir": {"short": "ELIXIR", "label": "Elixir"},
}

FAMILY_PT: dict[str, str] = {
    "Wood & Root": "Amadeirado & Raízes",
    "White Bloom": "Floral Branco",
    "Petal Garden": "Floral Clássico",
    "Green Leaf": "Verde & Aromático",
    "Velvet Sweet": "Doce & Gourmand",
    "Sunlit Citrus": "Cítrico Solar",
    "Spice Route": "Especiado",
    "Orchard Fruit": "Frutado",
    "Amber & Resin": "Âmbar & Resinoso",
    "Powder Veil": "Atalcado",
    "Ocean Mist": "Aquático & Marinho",
    "Smoke & Leather": "Couro & Esfumaçado",
    "Skin & Musk": "Almiscarado & Pele",
    "Tea & Herb": "Chá & Herbal",
}

CHARACTER_PT: dict[str, str] = {
    "floral": "Floral",
    "warm": "Quente",
    "citrusy": "Cítrico",
    "fresh": "Fresco",
    "sweet": "Doce",
    "spicy": "Especiado",
    "woody": "Amadeirado",
    "fruity": "Frutado",
    "earthy": "Terroso",
    "creamy": "Cremoso",
    "herbal": "Herbal",
    "powdery": "Atalcado",
    "resinous": "Resinoso",
    "musky": "Almiscarado",
    "green": "Verde",
    "smoky": "Esfumaçado",
    "leathery": "Couro",
    "aquatic": "Aquático",
    "aromatic": "Aromático",
    "vanilla": "Baunilha",
    "amber": "Âmbar",
    "dry": "Seco",
    "rich": "Intenso",
    "clean": "Limpo",
    "soft": "Suave",
    "dark": "Noturno/Escuro",
    "bright": "Luminoso",
    "balsamic": "Balsâmico",
    "boozy": "Licoroso",
    "metallic": "Metálico",
    "salty": "Salgado",
    "mineral": "Mineral",
}

SEASON_PT: dict[str, str] = {
    "spring": "Primavera",
    "summer": "Verão",
    "autumn": "Outono",
    "winter": "Inverno",
}

TIME_PT: dict[str, str] = {
    "day": "Dia",
    "evening": "Fim de tarde",
    "night": "Noite",
}

# Paleta realista de líquido e metal baseada na família olfativa
FAMILY_VISUALS: dict[str, dict[str, str]] = {
    "Wood & Root": {"liquid": "#b57435", "accent": "#d99b52", "metal": "#c9a86a", "shape": "rectangular"},
    "White Bloom": {"liquid": "#f4e6c8", "accent": "#f5d79c", "metal": "#e5d3a3", "shape": "rounded"},
    "Petal Garden": {"liquid": "#e8b4b8", "accent": "#f29ca3", "metal": "#e0c097", "shape": "cylindrical"},
    "Green Leaf": {"liquid": "#9bbf8a", "accent": "#76a665", "metal": "#c8cfd6", "shape": "cylindrical"},
    "Velvet Sweet": {"liquid": "#c87d4b", "accent": "#e09f5a", "metal": "#d4af37", "shape": "rounded"},
    "Sunlit Citrus": {"liquid": "#efd267", "accent": "#f5c542", "metal": "#d8dce0", "shape": "cylindrical"},
    "Spice Route": {"liquid": "#a84c28", "accent": "#d46a3b", "metal": "#b88a44", "shape": "rectangular"},
    "Orchard Fruit": {"liquid": "#e38b7d", "accent": "#f07c6e", "metal": "#e2c799", "shape": "rounded"},
    "Amber & Resin": {"liquid": "#9c4e1f", "accent": "#cf7832", "metal": "#c99a3e", "shape": "rectangular"},
    "Powder Veil": {"liquid": "#dfd1dc", "accent": "#c8b2c4", "metal": "#d6c6b2", "shape": "rounded"},
    "Ocean Mist": {"liquid": "#7db8d6", "accent": "#5aa2c9", "metal": "#cfd8e3", "shape": "cylindrical"},
    "Smoke & Leather": {"liquid": "#5c3b28", "accent": "#8f5c3e", "metal": "#3a3a3e", "shape": "rectangular"},
    "Skin & Musk": {"liquid": "#e9dfd5", "accent": "#d4c4b5", "metal": "#d9d2c5", "shape": "cylindrical"},
    "Tea & Herb": {"liquid": "#b8c79b", "accent": "#8fa66d", "metal": "#c4c9c0", "shape": "rectangular"},
}

SHAPES = ["rectangular", "cylindrical", "rounded"]


def split_clean(raw: str | None) -> list[str]:
    if not raw:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in raw.split(";"):
        cleaned = " ".join(item.strip().split())
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


def parse_int(raw: str | None) -> int | None:
    if not raw or not raw.strip():
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def pick_visual(perfume_id: str, family: str, concentration: str) -> dict[str, str]:
    base = FAMILY_VISUALS.get(
        family,
        {"liquid": "#d6b072", "accent": "#e0ba7d", "metal": "#c9a86a", "shape": "rectangular"},
    ).copy()
    # Pequena variação determinística de silhueta para diversidade visual
    h = int(hashlib.md5(perfume_id.encode("utf-8")).hexdigest()[:4], 16)
    if concentration in ("extrait", "elixir", "parfum"):
        base["metal"] = "#d4af37"
    if h % 5 == 0:
        base["shape"] = SHAPES[h % len(SHAPES)]
    return base


def build_clean_dataset() -> dict[str, Any]:
    with RAW_CSV.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    cleaned: list[dict[str, Any]] = []
    stats = {
        "total_raw": len(rows),
        "pyramid_fallback_count": 0,
        "missing_concentration_count": 0,
    }

    for row in rows:
        pid = row["id"].strip()
        name = " ".join(row["name"].strip().split())
        house = " ".join(row["house"].strip().split())
        conc_raw = (row.get("concentration") or "").strip().lower()
        conc_info = CONCENTRATION_LABELS.get(conc_raw)
        if not conc_info:
            stats["missing_concentration_count"] += 1
            conc_short = "FRAGRANCE"
            conc_label = "Fragrância"
        else:
            conc_short = conc_info["short"]
            conc_label = conc_info["label"]

        top_notes = split_clean(row.get("top_notes"))
        heart_notes = split_clean(row.get("heart_notes"))
        base_notes = split_clean(row.get("base_notes"))
        all_notes = split_clean(row.get("notes"))

        has_pyramid = bool(top_notes or heart_notes or base_notes)
        if not has_pyramid and all_notes:
            stats["pyramid_fallback_count"] += 1

        family = (row.get("family") or "").strip()
        secondary_family = (row.get("secondary_family") or "").strip() or None
        characters = [c.lower() for c in split_clean(row.get("character"))]
        seasons = [s.lower() for s in split_clean(row.get("seasons"))]
        times = [t.lower() for t in split_clean(row.get("times_of_day"))]

        cleaned.append(
            {
                "id": pid,
                "name": name,
                "house_id": (row.get("house_id") or "").strip(),
                "house": house,
                "year": parse_int(row.get("year")),
                "perfumers": split_clean(row.get("perfumers")),
                "concentration": conc_raw or None,
                "concentration_short": conc_short,
                "concentration_label": conc_label,
                "family": family,
                "family_pt": FAMILY_PT.get(family, family),
                "secondary_family": secondary_family,
                "secondary_family_pt": FAMILY_PT.get(secondary_family, secondary_family)
                if secondary_family
                else None,
                "character": characters,
                "character_pt": [CHARACTER_PT.get(c, c.capitalize()) for c in characters],
                "seasons": seasons,
                "seasons_pt": [SEASON_PT.get(s, s.capitalize()) for s in seasons],
                "times_of_day": times,
                "times_of_day_pt": [TIME_PT.get(t, t.capitalize()) for t in times],
                "has_pyramid": has_pyramid,
                "top_notes": top_notes,
                "heart_notes": heart_notes,
                "base_notes": base_notes,
                "notes": all_notes,
                "description": " ".join((row.get("description") or "").strip().split()),
                "popularity_rank": parse_int(row.get("popularity_rank")),
                "url": (row.get("url") or "").strip(),
                "visual": pick_visual(pid, family, conc_raw),
            }
        )

    # Ordenação padrão: mais populares primeiro, depois ordem alfabética
    cleaned.sort(key=lambda p: (p["popularity_rank"] is None, p["popularity_rank"] or 999999, p["name"].lower()))
    stats["total_clean"] = len(cleaned)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as f:
        json.dump({"stats": stats, "perfumes": cleaned}, f, ensure_ascii=False, indent=2)

    return stats


if __name__ == "__main__":
    result = build_clean_dataset()
    print("Dataset limpo gerado com sucesso:", OUT_JSON)
    print(json.dumps(result, indent=2, ensure_ascii=False))
