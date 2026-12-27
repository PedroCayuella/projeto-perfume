"""Baixa sob demanda as fotos reais dos frascos do dataset doevent/perfume (Hugging Face)
usando HTTP Range requests (RemoteZip), com:
- Matching exato + normalizado (remove concentrações como EDP/EDT/Parfum para casar mais importados)
- Prioridade máxima para 100% dos perfumes brasileiros (todos os Malbecs, Natura, Eudora, Jequiti...)
- Salvamento incremental em data/processed/perfumes_clean.json a cada lote concluído
"""

from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from remotezip import RemoteZip

ZIP_URL = "https://huggingface.co/datasets/doevent/perfume/resolve/main/images.zip"

ROOT_DIR = Path(__file__).resolve().parent.parent
DOEVENT_CSV = ROOT_DIR / "raw" / "doevent_perfumes.csv"
CLEAN_JSON = ROOT_DIR / "processed" / "perfumes_clean.json"
IMAGES_DIR = ROOT_DIR / "images"

STRIP_WORDS = (
    "eau de parfum",
    "eau de toilette",
    "eau de cologne",
    "extrait de parfum",
    "parfum",
    "edp",
    "edt",
    "edc",
    "pour homme",
    "pour femme",
    "for men",
    "for women",
    "masculino",
    "feminino",
    "desodorante colonia",
    "colonia",
)


def slug(text: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        "-",
        unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower(),
    ).strip("-")


def core_name_slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    for w in STRIP_WORDS:
        s = re.sub(rf"\b{re.escape(w)}\b", " ", s)
    return slug(s)


def build_image_map(perfumes: list[dict]) -> dict[str, str]:
    exact_keys: dict[tuple[str, str], str] = {}
    core_keys: dict[tuple[str, str], str] = {}
    for p in perfumes:
        h = slug(p["house"])
        exact_keys[(h, slug(p["name"]))] = p["id"]
        cn = core_name_slug(p["name"])
        if cn:
            core_keys.setdefault((h, cn), p["id"])

    matched: dict[str, str] = {}
    with DOEVENT_CSV.open("r", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f, delimiter="|"):
            img = (row.get("image_name") or "").strip()
            if not img:
                continue
            h = slug(row.get("brand") or "")
            n_raw = row.get("name_perfume") or ""
            k_exact = (h, slug(n_raw))
            if k_exact in exact_keys:
                matched[exact_keys[k_exact]] = f"images/{img}"
                continue
            k_core = (h, core_name_slug(n_raw))
            if k_core in core_keys and core_keys[k_core] not in matched:
                matched[core_keys[k_core]] = f"images/{img}"
    return matched


def link_existing_images() -> tuple[int, int, int]:
    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    perfumes = payload["perfumes"]
    linked = 0
    br_linked = 0
    malbec_linked = 0
    for p in perfumes:
        img_file = IMAGES_DIR / f"{p['id']}.jpg"
        if img_file.exists() and img_file.stat().st_size > 500:
            p["image_url"] = f"/images/{p['id']}.jpg"
            linked += 1
            if p.get("is_brazilian"):
                br_linked += 1
            if "malbec" in p["name"].lower():
                malbec_linked += 1
        else:
            p["image_url"] = None

    payload["stats"]["total_with_images"] = linked
    CLEAN_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return linked, br_linked, malbec_linked


def download_batch(items: list[tuple[str, str]]) -> int:
    ok = 0
    with RemoteZip(ZIP_URL) as zf:
        for pid, zip_path in items:
            dest = IMAGES_DIR / f"{pid}.jpg"
            if dest.exists() and dest.stat().st_size > 500:
                ok += 1
                continue
            try:
                data = zf.read(zip_path)
                dest.write_bytes(data)
                ok += 1
            except Exception:
                pass
    return ok


def main(only_brazilian: bool = False, link_only: bool = False, workers: int = 8) -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    if link_only:
        linked, br_linked, malbec_linked = link_existing_images()
        print(f"Vinculadas: {linked} fotos ({br_linked} nacionais, {malbec_linked} Malbecs).")
        return

    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    perfumes = payload["perfumes"]
    img_map = build_image_map(perfumes)
    print(f"Total de perfumes com foto real mapeada: {len(img_map)} de {len(perfumes)}")

    # Ordena: 1) Malbecs e icônicos BR, 2) todos os outros BR, 3) importados populares
    def sort_key(p: dict) -> tuple[int, int, str]:
        is_malbec = 0 if "malbec" in p["name"].lower() else 1
        is_br = 0 if p.get("is_brazilian") else 1
        rank = p.get("popularity_rank") or 999999
        return (is_malbec, is_br, f"{rank:06d}-{p['name'].lower()}")

    candidates = [p for p in perfumes if p["id"] in img_map]
    if only_brazilian:
        candidates = [p for p in candidates if p.get("is_brazilian")]
    candidates.sort(key=sort_key)

    pending = [
        (p["id"], img_map[p["id"]])
        for p in candidates
        if not ((IMAGES_DIR / f"{p['id']}.jpg").exists() and (IMAGES_DIR / f"{p['id']}.jpg").stat().st_size > 500)
    ]
    print(f"Faltam baixar: {len(pending)} imagens (já existentes são preservadas).")

    # Processa em rodadas de 160 imagens salvando o JSON a cada rodada
    round_size = 160
    for start in range(0, len(pending), round_size):
        batch = pending[start : start + round_size]
        chunk_size = max(1, (len(batch) + workers - 1) // workers)
        chunks = [batch[i : i + chunk_size] for i in range(0, len(batch), chunk_size)]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(download_batch, c) for c in chunks]
            for fut in as_completed(futures):
                fut.result()
        linked, br_linked, malbec_linked = link_existing_images()
        print(f"  Salvo! Total vinculadas: {linked} ({br_linked} nacionais, {malbec_linked} Malbecs)")


if __name__ == "__main__":
    main(
        only_brazilian="--br-only" in sys.argv,
        link_only="--link-only" in sys.argv,
    )
