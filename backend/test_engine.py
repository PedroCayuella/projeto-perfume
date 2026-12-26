"""Smoke test rápido do motor de similaridade e da API FastAPI."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.similarity import PerfumeEngine


def main() -> None:
    data_path = Path(__file__).resolve().parent.parent / "data" / "processed" / "perfumes_clean.json"
    engine = PerfumeEngine(data_path)
    assert len(engine.perfumes) > 1000, "Dataset vazio ou incompleto"
    print(f"OK — {len(engine.perfumes)} perfumes carregados no motor.")

    for pid in ("ysl-libre", "guerlain-shalimar"):
        perfume = engine.get_by_id(pid)
        assert perfume is not None, f"Perfume {pid} não encontrado"
        sims = engine.get_similar(pid, limit=4)
        assert len(sims) == 4, f"Esperava 4 similares para {pid}"
        print(f"\n=== {perfume['name']} ({perfume['house']}) ===")
        for item in sims:
            p = item["perfume"]
            print(f"  {item['similarity']}% — {p['name']} ({p['house']}) | {item['reason']}")

    recs = engine.recommend_from_shelf(["ysl-libre", "guerlain-shalimar"], limit=3)
    assert len(recs) == 3
    print("\n=== Recomendações para Prateleira ===")
    for r in recs:
        print(f"  {r['similarity']}% — {r['perfume']['name']} (puxado por {r['closest_in_shelf']['name']})")


if __name__ == "__main__":
    main()
