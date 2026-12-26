"""Baixa os datasets abertos de perfumes para data/raw/.

Fontes:
1. Scento Perfume Dataset (CC BY 4.0) — ~1.479 perfumes internacionais com pirâmide completa
   https://github.com/Scento-com/perfume-dataset
2. Doevent Perfume Dataset (Hugging Face) — ~26.319 perfumes globais, incluindo ~796 perfumes brasileiros
   (O Boticário, Natura, Jequiti, Eudora, Hinode, Ciclo, Fiorucci, etc.)
   https://huggingface.co/datasets/doevent/perfume
"""

from pathlib import Path
import urllib.request

DOWNLOADS = [
    ("perfumes.csv", "https://raw.githubusercontent.com/Scento-com/perfume-dataset/main/perfumes.csv"),
    ("houses.csv", "https://raw.githubusercontent.com/Scento-com/perfume-dataset/main/houses.csv"),
    ("materials.csv", "https://raw.githubusercontent.com/Scento-com/perfume-dataset/main/materials.csv"),
    ("doevent_perfumes.csv", "https://huggingface.co/datasets/doevent/perfume/resolve/main/perfumes.csv"),
]

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for filename, url in DOWNLOADS:
        dest = RAW_DIR / filename
        print(f"Baixando {filename} -> {dest}")
        urllib.request.urlretrieve(url, dest)
        size_kb = dest.stat().st_size / 1024
        print(f"  OK ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
