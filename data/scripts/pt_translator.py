"""Tradução de notas olfativas e geração de descrições naturais em Português do Brasil."""

from __future__ import annotations

import re
from typing import Any

NOTES_PT: dict[str, str] = {
    "musk": "Almíscar",
    "white musk": "Almíscar Branco",
    "bergamot": "Bergamota",
    "vanilla": "Baunilha",
    "sandalwood": "Sândalo",
    "patchouli": "Patchouli",
    "amber": "Âmbar",
    "jasmine": "Jasmim",
    "jasmine sambac": "Jasmim Sambac",
    "cedarwood": "Cedro",
    "cedar": "Cedro",
    "rose": "Rosa",
    "damask rose": "Rosa Damascena",
    "turkish rose": "Rosa Turca",
    "mandarin": "Mandarina",
    "vetiver": "Vetiver",
    "lemon": "Limão Siciliano",
    "lavender": "Lavanda",
    "lavandin": "Lavandim",
    "tonka bean": "Fava Tonka",
    "orange blossom": "Flor de Laranjeira",
    "pink pepper": "Pimenta Rosa",
    "black pepper": "Pimenta Preta",
    "pepper": "Pimenta",
    "cardamom": "Cardamomo",
    "iris": "Íris",
    "geranium": "Gerânio",
    "violet": "Violeta",
    "violet leaf": "Folha de Violeta",
    "violet leaves": "Folhas de Violeta",
    "grapefruit": "Toranja",
    "apple": "Maçã",
    "green apple": "Maçã Verde",
    "red apple": "Maçã Vermelha",
    "pear": "Pera",
    "oakmoss": "Musgo de Carvalho",
    "leather": "Couro",
    "suede": "Camurça",
    "lily of the valley": "Lírio-do-Vale",
    "lily": "Lírio",
    "peach": "Pêssego",
    "ginger": "Gengibre",
    "nutmeg": "Noz-Moscada",
    "cinnamon": "Canela",
    "benzoin": "Benjoim",
    "raspberry": "Framboesa",
    "freesia": "Frésia",
    "peony": "Peônia",
    "oud": "Oud",
    "saffron": "Açafrão",
    "woody notes": "Notas Amadeiradas",
    "wood": "Madeiras Nobres",
    "woods": "Madeiras Nobres",
    "cashmeran": "Cashmeran",
    "cashmere wood": "Madeira de Cashmere",
    "neroli": "Néroli",
    "mint": "Hortelã",
    "peppermint": "Hortelã-Pimenta",
    "orange": "Laranja",
    "bitter orange": "Laranja Amarga",
    "blood orange": "Laranja Sanguínea",
    "clary sage": "Sálvia Esclareia",
    "sage": "Sálvia",
    "ylang-ylang": "Ylang-Ylang",
    "plum": "Ameixa",
    "magnolia": "Magnólia",
    "gardenia": "Gardênia",
    "blackcurrant": "Cassis",
    "blackcurrant bud": "Broto de Cassis",
    "cassis": "Cassis",
    "tuberose": "Tuberosa",
    "caramel": "Caramelo",
    "incense": "Incenso",
    "frankincense": "Olíbano",
    "olibanum": "Olíbano",
    "pineapple": "Abacaxi",
    "ambroxan": "Ambroxan",
    "labdanum": "Ládano",
    "ciste labdanum": "Ládano",
    "ambergris": "Âmbar Cinzento",
    "amberwood": "Madeira de Âmbar",
    "rosemary": "Alecrim",
    "orchid": "Orquídea",
    "lychee": "Lichia",
    "praline": "Pralinê",
    "lime": "Lima",
    "heliotrope": "Heliotrópio",
    "osmanthus": "Osmanto",
    "guaiac wood": "Madeira Guaiac",
    "floral notes": "Notas Florais",
    "coriander": "Coentro",
    "tobacco": "Tabaco",
    "juniper": "Zimbro",
    "juniper berries": "Bagas de Zimbro",
    "petitgrain": "Petitgrain",
    "apricot": "Damasco",
    "strawberry": "Morango",
    "citruses": "Notas Cítricas",
    "citrus": "Notas Cítricas",
    "coffee": "Café",
    "green notes": "Notas Verdes",
    "green leaves": "Folhas Verdes",
    "cherry": "Cereja",
    "sour cherry": "Cereja Ácida",
    "coconut": "Coco",
    "myrrh": "Mirra",
    "elemi": "Elemi",
    "tea": "Chá",
    "green tea": "Chá Verde",
    "black tea": "Chá Preto",
    "white tea": "Chá Branco",
    "clove": "Cravo",
    "cloves": "Cravo-da-Índia",
    "almond": "Amêndoa",
    "bitter almond": "Amêndoa Amarga",
    "rum": "Rum",
    "cognac": "Conhaque",
    "whiskey": "Whisky",
    "honey": "Mel",
    "cypriol": "Cipriol",
    "melon": "Melão",
    "watermelon": "Melancia",
    "cypress": "Cipreste",
    "honeysuckle": "Madressilva",
    "fig": "Figo",
    "fig leaf": "Folha de Figo",
    "artemisia": "Artemísia",
    "tangerine": "Tangerina",
    "anise": "Anis",
    "star anise": "Anis Estrelado",
    "fruity notes": "Notas Frutadas",
    "carnation": "Cravo (Flor)",
    "basil": "Manjericão",
    "spice": "Especiarias",
    "spicy notes": "Notas Especiadas",
    "sea notes": "Notas Marinhas",
    "watery notes": "Notas Aquáticas",
    "marine notes": "Notas Marinhas",
    "galbanum": "Gálbano",
    "ambrette": "Ambreta",
    "thyme": "Tomilho",
    "blackberry": "Amora",
    "rhubarb": "Ruibarbo",
    "mango": "Manga",
    "passionfruit": "Maracujá",
    "passion fruit": "Maracujá",
    "guava": "Goiaba",
    "pomegranate": "Romã",
    "chocolate": "Chocolate",
    "dark chocolate": "Chocolate Amargo",
    "cacao": "Cacau",
    "cocoa": "Cacau",
    "palo santo": "Palo Santo",
    "pine": "Pinho",
    "birch": "Bétula",
    "moss": "Musgo",
    "salt": "Sal Marinho",
    "sea salt": "Sal Marinho",
    "aldehydes": "Aldeídos",
    "mimosa": "Mimosa",
    "lotus": "Lótus",
    "water lily": "Vitória-Régia",
    "frangipani": "Jasmim-Manga",
    "heliotropin": "Heliotropina",
    "opoponax": "Opoponax",
    "styrax": "Estoraque",
    "tolu balsam": "Bálsamo de Tolu",
    "peru balsam": "Bálsamo do Peru",
    "orris": "Raiz de Íris",
    "orris root": "Raiz de Íris",
    "violet root": "Raiz de Violeta",
    "licorice": "Alcaçuz",
    "cumin": "Cominho",
    "bay leaf": "Folha de Louro",
    "eucalyptus": "Eucalipto",
    "pine needles": "Agulhas de Pinho",
    "hazelnut": "Avelã",
    "pistachio": "Pistache",
    "walnut": "Noz",
    "milk": "Notas Lácteas",
    "cream": "Creme",
    "sugar": "Açúcar",
    "cotton candy": "Algodão-Doce",
    "marshmallow": "Marshmallow",
    "beeswax": "Cera de Abelha",
    "hay": "Feno",
    "smoke": "Notas Esfumaçadas",
    "tar": "Alcatrão",
    "mineral notes": "Notas Minerais",
    "powdery notes": "Notas Atalcadas",
    "sweet notes": "Notas Doces",
    "solar notes": "Notas Solares",
    "ozonic notes": "Notas Ozônicas",
    "gourmand notes": "Notas Gourmand",
    "resin": "Resinas",
    "resins": "Resinas",
}


def translate_note(note: str) -> str:
    key = " ".join(note.strip().lower().split())
    if key in NOTES_PT:
        return NOTES_PT[key]
    # Regras simples para variações compostas não mapeadas diretamente
    if key.endswith(" notes"):
        base = key[: -len(" notes")]
        if base in NOTES_PT:
            return f"Notas de {NOTES_PT[base]}"
    if key.endswith(" blossom"):
        base = key[: -len(" blossom")]
        if base in NOTES_PT:
            return f"Flor de {NOTES_PT[base]}"
    if key.endswith(" leaf") or key.endswith(" leaves"):
        base = re.sub(r"\s+leav(es|f)$", "", key).replace(" leaf", "")
        if base in NOTES_PT:
            return f"Folha de {NOTES_PT[base]}"
    if key.endswith(" wood"):
        base = key[: -len(" wood")]
        if base in NOTES_PT:
            return f"Madeira de {NOTES_PT[base]}"
    return note.strip()


def translate_notes(notes: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for n in notes:
        tr = translate_note(n)
        if tr.lower() not in seen:
            seen.add(tr.lower())
            out.append(tr)
    return out


def _join_pt(items: list[str], max_items: int = 3) -> str:
    subset = items[:max_items]
    if not subset:
        return ""
    if len(subset) == 1:
        return subset[0]
    return ", ".join(subset[:-1]) + " e " + subset[-1]


def generate_description_pt(perfume: dict[str, Any]) -> str:
    """Gera uma descrição clara, vendedora e natural em Português do Brasil."""
    family_pt = perfume.get("family_pt") or "Perfumaria Fina"
    gender_pt = perfume.get("gender_pt")
    chars_pt: list[str] = perfume.get("character_pt") or []
    seasons_pt: list[str] = perfume.get("seasons_pt") or []
    times_pt: list[str] = perfume.get("times_of_day_pt") or []

    # Abertura com concordância correta em português
    if gender_pt == "Masculino":
        opener = "Perfume masculino"
    elif gender_pt == "Feminino":
        opener = "Perfume feminino"
    elif gender_pt == "Compartilhável":
        opener = "Fragrância compartilhável"
    else:
        opener = "Fragrância"

    if chars_pt:
        vibe = _join_pt([c.lower() for c in chars_pt], max_items=3)
        intro = f"{opener} da família {family_pt}, com perfil {vibe}."
    else:
        intro = f"{opener} da família {family_pt}."

    # Corpo olfativo
    top_pt: list[str] = perfume.get("top_notes_pt") or []
    heart_pt: list[str] = perfume.get("heart_notes_pt") or []
    base_pt: list[str] = perfume.get("base_notes_pt") or []
    all_pt: list[str] = perfume.get("notes_pt") or []

    body = ""
    if perfume.get("has_pyramid") and (top_pt or heart_pt or base_pt):
        parts: list[str] = []
        if top_pt:
            parts.append(f"abre com {_join_pt(top_pt, 3)}")
        if heart_pt:
            parts.append(f"evolui para um coração de {_join_pt(heart_pt, 3)}")
        if base_pt:
            parts.append(f"e finaliza com fundo marcante de {_join_pt(base_pt, 3)}")
        if parts:
            sentence = ", ".join(parts[:-1]) + (" " + parts[-1] if len(parts) > 1 else parts[0])
            body = sentence[0].upper() + sentence[1:] + "."
    elif all_pt:
        body = f"Combina notas de destaque de {_join_pt(all_pt, 5)}."

    # Ocasião
    occasion = ""
    if seasons_pt and times_pt:
        occasion = f" Ótima escolha para {_join_pt(seasons_pt, 2)}, especialmente durante {_join_pt([t.lower() for t in times_pt], 2)}."
    elif seasons_pt:
        occasion = f" Combina muito bem com {_join_pt(seasons_pt, 2)}."

    return f"{intro} {body}{occasion}".strip()
