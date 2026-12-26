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

    br_total = engine.search(only_brazilian=True)["total"]
    assert br_total >= 800, f"Esperava >= 800 nacionais, veio {br_total}"
    malbecs = engine.search(q="Malbec", limit=5)["items"]
    assert len(malbecs) > 0, "Nenhum Malbec encontrado"
    m0 = malbecs[0]
    print(f"\n=== Perfumes Nacionais ({br_total}) | {m0['name']} ({m0['house']}) ===")
    for s in engine.get_similar(m0["id"], limit=5):
        tag = "BR" if s["perfume"].get("is_brazilian") else "INT"
        print(f"  [{tag}] {s['similarity']}% — {s['perfume']['name']} ({s['perfume']['house']}) | {s['reason']}")


if __name__ == "__main__":
    main()
