"""Pipeline de limpeza, unificação e enriquecimento do dataset de perfumes.

Unifica:
1. data/raw/perfumes.csv (Scento CC BY 4.0 — 1.479 perfumes internacionais com pirâmide completa)
2. data/raw/doevent_perfumes.csv (Hugging Face doevent/perfume — 796 perfumes brasileiros:
   O Boticário, Natura, Jequiti, Eudora, Hinode, Ciclo, Fiorucci, etc.)

Gera data/processed/perfumes_clean.json com:
- Normalização de notas e acordes (removendo ruídos e padronizando para cruzamento entre bases)
- Fallback seguro quando a pirâmide (topo/coração/fundo) não está separada
- Identificação de perfumes nacionais (`is_brazilian`, `origin`, `gender_pt`)
- Traduções PT-BR de famílias, acordes, estações e períodos
- Atributos visuais derivados para o motor 3D (cor do líquido, metal e silhueta)
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from pt_translator import generate_description_pt, translate_notes

ROOT_DIR = Path(__file__).resolve().parent.parent
SCENTO_CSV = ROOT_DIR / "raw" / "perfumes.csv"
DOEVENT_CSV = ROOT_DIR / "raw" / "doevent_perfumes.csv"
PROCESSED_DIR = ROOT_DIR / "processed"
OUT_JSON = PROCESSED_DIR / "perfumes_clean.json"

CONCENTRATION_LABELS: dict[str, dict[str, str]] = {
    "eau-de-parfum": {"short": "EDP", "label": "Eau de Parfum"},
    "eau-de-toilette": {"short": "EDT", "label": "Eau de Toilette"},
    "extrait": {"short": "EXTRAIT", "label": "Extrait de Parfum"},
    "parfum": {"short": "PARFUM", "label": "Parfum"},
    "eau-de-cologne": {"short": "EDC", "label": "Eau de Cologne"},
    "elixir": {"short": "ELIXIR", "label": "Elixir"},
    "deo-colonia": {"short": "COLÔNIA", "label": "Desodorante Colônia"},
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

DOEVENT_FAMILY_MAP: dict[str, str] = {
    "FLORAL": "Petal Garden",
    "WOODY": "Wood & Root",
    "AROMATIC FOUGERE": "Green Leaf",
    "AMBERY (ORIENTAL)": "Amber & Resin",
    "CHYPRE": "Wood & Root",
    "CITRUS": "Sunlit Citrus",
    "LEATHER": "Smoke & Leather",
    "FRUITY": "Orchard Fruit",
    "WATERY": "Ocean Mist",
    "SPICY": "Spice Route",
    "GREEN": "Green Leaf",
    "GOURMAND": "Velvet Sweet",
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

GENDER_PT: dict[str, str] = {
    "male": "Masculino",
    "female": "Feminino",
    "unisex": "Compartilhável",
}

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

NICHE_HOUSES = {
    "creed", "byredo", "le labo", "parfums de marly", "mfk", "maison francis kurkdjian",
    "xerjoff", "amouage", "nishane", "diptyque", "jo malone", "jo malone london",
    "tom ford", "kilian", "by kilian", "initio", "memo paris", "penhaligon's",
    "frederic malle", "acqua di parma", "tiziana terenzi", "roja dove", "clive christian",
    "ex nihilo", "bdk parfums", "vilhelm parfumerie", "ds & durga", "aesop", "serge lutens",
}

BR_HOUSE_PRICES: dict[str, int] = {
    "o boticário": 209,
    "o boticario": 209,
    "natura": 189,
    "eudora": 159,
    "jequiti": 119,
    "hinode": 169,
    "granado": 249,
    "phebo": 189,
    "mahogany": 179,
    "avatim": 189,
    "ciclo": 109,
    "fiorucci": 95,
    "forum": 165,
    "giovanna baby": 89,
    "colcci": 149,
    "sol de janeiro": 289,
    "avon": 99,
}


def estimate_price_brl(
    house: str, name: str, concentration: str, is_brazilian: bool
) -> dict[str, Any]:
    """Calcula estimativa realista de preço médio no mercado brasileiro (100ml)."""
    h_low = house.lower().strip()
    n_low = name.lower().strip()

    if is_brazilian:
        base = BR_HOUSE_PRICES.get(h_low, 159)
        if any(k in n_low for k in ("essencial", "zaad", "lily", "elysée", "elysee", "botica 214", "malbec signature", "malbec black")):
            base = max(base, 259)
        elif any(k in n_low for k in ("malbec", "una", "ilia", "ilía", "luna")):
            base = max(base, 209)
        tier = "Nacional"
    elif h_low in NICHE_HOUSES:
        base = 1790
        if concentration in ("extrait", "elixir", "parfum"):
            base = 2290
        tier = "Alta Perfumaria (Nicho)"
    else:
        base = 640
        if concentration == "eau-de-toilette":
            base = 540
        elif concentration in ("extrait", "elixir", "parfum"):
            base = 820
        elif concentration == "eau-de-cologne":
            base = 440
        tier = "Importado Designer"

    # Faixa +/- 12% arredondada de 10 em 10
    low = int(round((base * 0.88) / 10.0) * 10)
    high = int(round((base * 1.12) / 10.0) * 10)
    return {
        "price_avg_brl": base,
        "price_min_brl": low,
        "price_max_brl": high,
        "price_tier": tier,
    }

BR_BRANDS_LOWER = {
    "o boticário",
    "o boticario",
    "natura",
    "jequiti",
    "eudora",
    "granado",
    "phebo",
    "hinode",
    "mahogany",
    "avatim",
    "ciclo",
    "fiorucci",
    "forum",
    "giovanna baby",
    "colcci",
    "sol de janeiro",
}


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")
    return slug or "item"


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


def clean_ingredient_name(note: str) -> str:
    # Remove qualificadores entre parênteses ex.: "Cedarwood (Virginia)" -> "Cedarwood"
    cleaned = re.sub(r"\s*\([^)]*\)", "", note).strip()
    # Se vier "Incense / Olibanum", pega a primeira forma limpa
    if " / " in cleaned:
        cleaned = cleaned.split(" / ")[0].strip()
    return " ".join(cleaned.split())


def parse_int(raw: str | None) -> int | None:
    if not raw or not raw.strip():
        return None
    try:
        return int(float(raw.strip()))
    except ValueError:
        return None


def pick_visual(perfume_id: str, family: str, concentration: str) -> dict[str, str]:
    base = FAMILY_VISUALS.get(
        family,
        {"liquid": "#d6b072", "accent": "#e0ba7d", "metal": "#c9a86a", "shape": "rectangular"},
    ).copy()
    h = int(hashlib.md5(perfume_id.encode("utf-8")).hexdigest()[:4], 16)
    if concentration in ("extrait", "elixir", "parfum"):
        base["metal"] = "#d4af37"
    if h % 5 == 0:
        base["shape"] = SHAPES[h % len(SHAPES)]
    return base


def extract_characters_from_doevent(family: str, subfamily: str, fragrances: str) -> list[str]:
    text = f"{family} {subfamily} {fragrances}".lower()
    mapping = [
        ("wood", "woody"),
        ("amber", "amber"),
        ("oriental", "warm"),
        ("floral", "floral"),
        ("flower", "floral"),
        ("fresh", "fresh"),
        ("crisp", "fresh"),
        ("citrus", "citrusy"),
        ("fruit", "fruity"),
        ("gourmand", "sweet"),
        ("sweet", "sweet"),
        ("spic", "spicy"),
        ("green", "green"),
        ("aromatic", "aromatic"),
        ("foug", "aromatic"),
        ("water", "aquatic"),
        ("leather", "leathery"),
        ("moss", "earthy"),
        ("chypre", "earthy"),
        ("musk", "musky"),
        ("powder", "powdery"),
    ]
    chars: list[str] = []
    for kw, tag in mapping:
        if kw in text and tag not in chars:
            chars.append(tag)
    return chars or ["floral"]


def infer_seasons_times(characters: list[str]) -> tuple[list[str], list[str]]:
    ch = set(characters)
    if ch & {"citrusy", "aquatic", "fresh", "green"}:
        return (["spring", "summer"], ["day"])
    if ch & {"amber", "warm", "sweet", "spicy", "leathery", "woody"}:
        return (["autumn", "winter"], ["evening", "night"])
    return (["spring", "autumn"], ["day", "evening"])


def build_clean_dataset() -> dict[str, Any]:
    cleaned: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()
    used_ids: set[str] = set()

    stats = {
        "total_scento": 0,
        "total_brazilian_added": 0,
        "pyramid_fallback_count": 0,
        "missing_concentration_count": 0,
    }

    # 1. Base Scento (internacionais com pirâmide completa)
    with SCENTO_CSV.open("r", encoding="utf-8") as f:
        scento_rows = list(csv.DictReader(f))

    for row in scento_rows:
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
        is_br = house.lower() in BR_BRANDS_LOWER

        seen_keys.add((slugify(house), slugify(name)))
        used_ids.add(pid)
        stats["total_scento"] += 1

        top_notes_pt = translate_notes(top_notes)
        heart_notes_pt = translate_notes(heart_notes)
        base_notes_pt = translate_notes(base_notes)
        notes_pt = translate_notes(all_notes)

        item_obj: dict[str, Any] = {
            "id": pid,
            "name": name,
            "house_id": (row.get("house_id") or "").strip(),
            "house": house,
            "origin": "Brasil" if is_br else "Internacional",
            "is_brazilian": is_br,
            "gender_pt": None,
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
            "top_notes_pt": top_notes_pt,
            "heart_notes_pt": heart_notes_pt,
            "base_notes_pt": base_notes_pt,
            "notes_pt": notes_pt,
            "description": "",
            "popularity_rank": parse_int(row.get("popularity_rank")),
            "url": (row.get("url") or "").strip(),
            "source": "scento",
            "visual": pick_visual(pid, family, conc_raw),
            **estimate_price_brl(house, name, conc_raw, is_br),
        }
        item_obj["description"] = generate_description_pt(item_obj)
        cleaned.append(item_obj)

    # 2. Perfumes Brasileiros (doevent/perfume — origin == Brazil)
    if DOEVENT_CSV.exists():
        with DOEVENT_CSV.open("r", encoding="utf-8", errors="replace") as f:
            doevent_rows = list(csv.DictReader(f, delimiter="|"))

        # Prioridade visual para marcas brasileiras mais procuradas
        br_brand_priority = {
            "o boticário": 1,
            "natura": 2,
            "eudora": 3,
            "jequiti": 4,
            "hinode": 5,
            "sol de janeiro": 6,
        }

        for row in doevent_rows:
            origin_raw = (row.get("origin") or "").strip().lower()
            house = " ".join((row.get("brand") or "").strip().split())
            name = " ".join((row.get("name_perfume") or "").strip().split())
            if not house or not name:
                continue
            if origin_raw != "brazil" and house.lower() not in BR_BRANDS_LOWER:
                continue

            dedup_key = (slugify(house), slugify(name))
            if dedup_key in seen_keys:
                continue

            raw_ing = (row.get("ingredients") or "").strip()
            try:
                parsed_ing = ast.literal_eval(raw_ing) if raw_ing else []
            except Exception:
                parsed_ing = []

            notes_seen: set[str] = set()
            notes: list[str] = []
            for item in parsed_ing:
                cleaned_note = clean_ingredient_name(str(item))
                if cleaned_note and cleaned_note.lower() not in notes_seen:
                    notes_seen.add(cleaned_note.lower())
                    notes.append(cleaned_note)

            if not notes:
                continue

            base_id = f"br-{slugify(house)}-{slugify(name)}"
            pid = base_id
            suffix = 2
            while pid in used_ids:
                pid = f"{base_id}-{suffix}"
                suffix += 1
            used_ids.add(pid)
            seen_keys.add(dedup_key)

            fam_raw = (row.get("family") or "").strip().upper()
            sub_raw = (row.get("subfamily") or "").strip().upper()
            frag_raw = (row.get("fragrances") or "").strip()

            family = DOEVENT_FAMILY_MAP.get(fam_raw, "Wood & Root")
            sec_family = DOEVENT_FAMILY_MAP.get(sub_raw)
            if sec_family == family:
                sec_family = None

            characters = extract_characters_from_doevent(fam_raw, sub_raw, frag_raw)
            seasons, times = infer_seasons_times(characters)
            gender_raw = (row.get("gender") or "").strip().lower()
            gender_pt = GENDER_PT.get(gender_raw)

            # Ranking leve para marcas icônicas aparecerem bem nas buscas
            brand_rank = br_brand_priority.get(house.lower(), 10)
            is_iconic = any(
                k in name.lower()
                for k in ("malbec", "kaiak", "essencial", "zaad", "floratta", "egeo", "lily", "quasar", "luna", "humor")
            )
            pop_rank = (50 + brand_rank) if is_iconic else None

            stats["total_brazilian_added"] += 1
            stats["pyramid_fallback_count"] += 1

            notes_pt = translate_notes(notes)
            br_obj: dict[str, Any] = {
                "id": pid,
                "name": name,
                "house_id": slugify(house),
                "house": house,
                "origin": "Brasil",
                "is_brazilian": True,
                "gender_pt": gender_pt,
                "year": parse_int(row.get("years")),
                "perfumers": [],
                "concentration": "deo-colonia",
                "concentration_short": "COLÔNIA",
                "concentration_label": "Perfumaria Brasileira",
                "family": family,
                "family_pt": FAMILY_PT.get(family, family),
                "secondary_family": sec_family,
                "secondary_family_pt": FAMILY_PT.get(sec_family, sec_family) if sec_family else None,
                "character": characters,
                "character_pt": [CHARACTER_PT.get(c, c.capitalize()) for c in characters],
                "seasons": seasons,
                "seasons_pt": [SEASON_PT.get(s, s.capitalize()) for s in seasons],
                "times_of_day": times,
                "times_of_day_pt": [TIME_PT.get(t, t.capitalize()) for t in times],
                "has_pyramid": False,
                "top_notes": [],
                "heart_notes": [],
                "base_notes": [],
                "notes": notes,
                "top_notes_pt": [],
                "heart_notes_pt": [],
                "base_notes_pt": [],
                "notes_pt": notes_pt,
                "description": "",
                "popularity_rank": pop_rank,
                "url": "",
                "source": "doevent-br",
                "visual": pick_visual(pid, family, "deo-colonia"),
                **estimate_price_brl(house, name, "deo-colonia", True),
            }
            br_obj["description"] = generate_description_pt(br_obj)
            cleaned.append(br_obj)

    cleaned.sort(
        key=lambda p: (
            p["popularity_rank"] is None,
            p["popularity_rank"] or 999999,
            p["name"].lower(),
        )
    )
    stats["total_clean"] = len(cleaned)
    stats["total_brazilian"] = sum(1 for p in cleaned if p["is_brazilian"])

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_JSON.open("w", encoding="utf-8") as f:
        json.dump({"stats": stats, "perfumes": cleaned}, f, ensure_ascii=False, indent=2)

    return stats


if __name__ == "__main__":
    result = build_clean_dataset()
    print("Dataset unificado gerado com sucesso:", OUT_JSON)
    print(json.dumps(result, indent=2, ensure_ascii=False))
