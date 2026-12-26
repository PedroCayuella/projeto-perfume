"""Baixa o dataset aberto Scento (CC BY 4.0) para data/raw/.

Fonte: https://github.com/Scento-com/perfume-dataset
Licença: CC BY 4.0
"""

from pathlib import Path
import urllib.request

BASE_URL = "https://raw.githubusercontent.com/Scento-com/perfume-dataset/main"
FILES = ["perfumes.csv", "houses.csv", "materials.csv"]

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for filename in FILES:
        url = f"{BASE_URL}/{filename}"
        dest = RAW_DIR / filename
        print(f"Baixando {filename} -> {dest}")
        urllib.request.urlretrieve(url, dest)
        size_kb = dest.stat().st_size / 1024
        print(f"  OK ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
