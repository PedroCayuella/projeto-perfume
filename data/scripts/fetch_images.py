"""Baixa sob demanda as fotos reais dos frascos do dataset doevent/perfume (Hugging Face)
usando HTTP Range requests (RemoteZip), sem precisar baixar o arquivo ZIP inteiro de 875 MB.

Salva as imagens em data/images/<perfume_id>.jpg e atualiza o campo `image_url`
em data/processed/perfumes_clean.json.
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from remotezip import RemoteZip

ZIP_URL = "https://huggingface.co/datasets/doevent/perfume/resolve/main/images.zip"

ROOT_DIR = Path(__file__).resolve().parent.parent
DOEVENT_CSV = ROOT_DIR / "raw" / "doevent_perfumes.csv"
CLEAN_JSON = ROOT_DIR / "processed" / "perfumes_clean.json"
IMAGES_DIR = ROOT_DIR / "images"


def slug(text: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        "-",
        unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower(),
    ).strip("-")


def build_image_map(perfumes: list[dict]) -> dict[str, str]:
    our_keys = {(slug(p["house"]), slug(p["name"])): p["id"] for p in perfumes}
    matched: dict[str, str] = {}
    with DOEVENT_CSV.open("r", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f, delimiter="|"):
            img = (row.get("image_name") or "").strip()
            if not img:
                continue
            k = (slug(row.get("brand") or ""), slug(row.get("name_perfume") or ""))
            if k in our_keys:
                matched[our_keys[k]] = f"images/{img}"
    return matched


def download_batch(items: list[tuple[str, str]]) -> int:
    """Cada thread mantém sua própria instância RemoteZip para reaproveitar a conexão."""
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


def link_existing_images() -> int:
    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    perfumes = payload["perfumes"]
    linked = 0
    malbec_linked = 0
    br_linked = 0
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
    print(f"Vinculadas: {linked} fotos ({br_linked} nacionais, {malbec_linked} Malbecs).")
    return linked


def main(max_images: int = 1600, workers: int = 8, link_only: bool = False) -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    if link_only:
        link_existing_images()
        return

    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    perfumes = payload["perfumes"]

    img_map = build_image_map(perfumes)
    print(f"Fotos reais mapeadas: {len(img_map)} de {len(perfumes)} perfumes.")

    ordered_ids = [p["id"] for p in perfumes if p["id"] in img_map]
    to_fetch = [(pid, img_map[pid]) for pid in ordered_ids[:max_images]]

    chunk_size = max(1, (len(to_fetch) + workers - 1) // workers)
    chunks = [to_fetch[i : i + chunk_size] for i in range(0, len(to_fetch), chunk_size)]

    total_ok = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(download_batch, chunk) for chunk in chunks]
        for fut in as_completed(futures):
            total_ok += fut.result()
            print(f"  Progresso: {total_ok}/{len(to_fetch)} imagens prontas...")

    link_existing_images()


if __name__ == "__main__":
    import sys

    main(link_only="--link-only" in sys.argv)
