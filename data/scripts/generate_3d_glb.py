"""Gera modelos 3D reais texturizados (.glb) a partir das fotos reais dos perfumes
usando o modelo open-source TripoSG (VAST-AI) hospedado no Hugging Face Spaces.

Fluxo:
  1) /run_segmentation -> recorta o frasco com precisão
  2) /image_to_3d      -> reconstrói a malha 3D real em 360° (.glb)
  3) /run_texture      -> gera a textura 3D PBR completa ao redor do frasco (.glb)

Uso:
  .\.venv\Scripts\python.exe data/scripts/generate_3d_glb.py br-o-boticario-malbec-club-intenso
  .\.venv\Scripts\python.exe data/scripts/generate_3d_glb.py --top-br 5
  .\.venv\Scripts\python.exe data/scripts/generate_3d_glb.py --link-only
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from gradio_client import Client, handle_file

ROOT_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT_DIR / "images"
MODELS_DIR = ROOT_DIR / "models"
CLEAN_JSON = ROOT_DIR / "processed" / "perfumes_clean.json"


def link_existing_models() -> int:
    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    linked = 0
    for p in payload["perfumes"]:
        glb = MODELS_DIR / f"{p['id']}.glb"
        if glb.exists() and glb.stat().st_size > 10_000:
            mtime = int(glb.stat().st_mtime)
            p["model_url"] = f"/models/{p['id']}.glb?v={mtime}"
            linked += 1
        else:
            p["model_url"] = None
    payload["stats"]["total_with_3d_models"] = linked
    CLEAN_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Vinculados: {linked} modelos 3D (.glb) em {CLEAN_JSON}.")
    return linked


def _extract_path(obj) -> Path | None:
    if isinstance(obj, str) and Path(obj).exists():
        return Path(obj)
    if isinstance(obj, dict):
        for key in ("path", "value"):
            v = obj.get(key)
            if isinstance(v, str) and Path(v).exists():
                return Path(v)
    return None


def generate_one(client: Client, perfume_id: str) -> bool:
    img_path = IMAGES_DIR / f"{perfume_id}.jpg"
    if not img_path.exists():
        print(f"[PULADO] Foto não encontrada para {perfume_id}: {img_path}")
        return False

    dest_glb = MODELS_DIR / f"{perfume_id}.glb"
    if dest_glb.exists() and dest_glb.stat().st_size > 10_000:
        print(f"[OK] Já existe: {dest_glb}")
        return True

    print(f"[1/3] Segmentando foto de {perfume_id} via TripoSG...")
    seg_res = client.predict(image=handle_file(str(img_path)), api_name="/run_segmentation")
    seg_path = _extract_path(seg_res) or img_path

    print(f"[2/3] Reconstruindo malha 3D real em 360° de {perfume_id}...")
    mesh_res = client.predict(
        image=handle_file(str(seg_path)),
        seed=42,
        num_inference_steps=35,
        guidance_scale=7.0,
        simplify=True,
        target_face_num=40000,
        api_name="/image_to_3d",
    )
    mesh_path = _extract_path(mesh_res)
    if not mesh_path:
        print(f"[ERRO] Malha 3D não gerada para {perfume_id}: {mesh_res}")
        return False

    print(f"[3/3] Aplicando textura PBR 360° em {perfume_id}...")
    final_path = mesh_path
    try:
        tex_res = client.predict(
            image=handle_file(str(seg_path)),
            mesh_path=handle_file(str(mesh_path)),
            seed=42,
            api_name="/run_texture",
        )
        tex_path = _extract_path(tex_res)
        if tex_path:
            final_path = tex_path
    except Exception as exc:
        print(f"[AVISO] Textura falhou ({exc}), salvando malha 3D pura.")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final_path, dest_glb)
    size_mb = dest_glb.stat().st_size / (1024 * 1024)
    print(f"[SUCESSO] {dest_glb.name} salvo ({size_mb:.2f} MB)!")
    return True


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]

    if "--link-only" in args:
        link_existing_models()
        return

    ids: list[str] = []
    if "--top-br" in args:
        idx = args.index("--top-br")
        n = int(args[idx + 1]) if idx + 1 < len(args) else 5
        payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
        for p in payload["perfumes"]:
            if p.get("is_brazilian") and p.get("image_url"):
                ids.append(p["id"])
                if len(ids) >= n:
                    break
    else:
        ids = [a for a in args if not a.startswith("-")]

    if not ids:
        print("Informe ao menos um ID de perfume ou use --top-br N.")
        return

    hf_token = os.environ.get("HF_TOKEN")
    client = Client("VAST-AI/TripoSG", hf_token=hf_token, verbose=False)
    for pid in ids:
        try:
            client.predict(api_name="/start_session")
            generate_one(client, pid)
        except Exception as exc:
            print(f"[ERRO] Falha em {pid}: {exc}")

    link_existing_models()


if __name__ == "__main__":
    main()
