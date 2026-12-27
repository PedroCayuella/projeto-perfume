"""Extrator de DNA Visual Real das Fotos de Perfumes (Visão Computacional -> Blender CAD).

Analisa cada uma das 1.650 fotos reais em data/images/<id>.jpg e extrai:
- Recorte preciso do fundo branco via flood-fill nas 4 bordas
- Proporção real (largura / altura) do frasco
- Perfil de largura normalizado em 20 fatias verticais (base -> tampa)
- Detecção automática da altura e largura da tampa (pelo estreitamento do pescoço)
- Classificação de silhueta: 'rectangular', 'cylindrical', 'tapered', 'curved'
- Cores reais dominantes separadas por região: corpo/vidro, tampa e ombro
- Estimativa de transparência do vidro (escuro/opaco vs colorido vs cristal claro)

Gera: data/processed/visual_dna.json
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_JSON = ROOT_DIR / "data" / "processed" / "perfumes_clean.json"
IMAGES_DIR = ROOT_DIR / "data" / "images"
DNA_OUT = ROOT_DIR / "data" / "processed" / "visual_dna.json"


def remove_white_bg_mask(arr: np.ndarray) -> np.ndarray:
    """Retorna máscara booleana True onde pertence ao frasco (False = fundo branco)."""
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)
    min_c = rgb.min(axis=2)
    max_c = rgb.max(axis=2)
    is_bg_candidate = (min_c > 224) & ((max_c - min_c) < 26)

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_bg_candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg_candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and not visited[cy - 1, cx] and is_bg_candidate[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx] and is_bg_candidate[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1] and is_bg_candidate[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1] and is_bg_candidate[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))

    return ~visited


def extract_region_color(rgb: np.ndarray, mask: np.ndarray, y0: int, y1: int) -> list[float]:
    """Extrai a cor mediana (em sRGB 0..1) dos pixels do frasco na faixa vertical [y0, y1)."""
    sub_mask = mask[y0:y1, :]
    if not sub_mask.any():
        return [0.25, 0.22, 0.20]
    pixels = rgb[y0:y1, :][sub_mask]
    # Ignora reflexos especulares puros (>245) para pegar a cor real do material
    non_spec = pixels[pixels.mean(axis=1) < 240]
    if len(non_spec) > 20:
        pixels = non_spec
    med = np.median(pixels, axis=0) / 255.0
    return [round(float(c), 4) for c in med]


def analyze_image(img_path: Path) -> dict[str, Any] | None:
    try:
        img = Image.open(img_path).convert("RGB")
        # Redimensiona para altura ~240px (rápido e super preciso para silhueta e cor)
        img.thumbnail((240, 240))
        arr = np.array(img, dtype=np.uint8)
    except Exception:
        return None

    mask = remove_white_bg_mask(arr)
    ys, xs = np.where(mask)
    if len(ys) < 100:
        return None

    y_min, y_max = int(ys.min()), int(ys.max())
    x_min, x_max = int(xs.min()), int(xs.max())
    crop_h = y_max - y_min + 1
    crop_w = x_max - x_min + 1
    if crop_h < 20 or crop_w < 10:
        return None

    crop_mask = mask[y_min : y_max + 1, x_min : x_max + 1]
    crop_rgb = arr[y_min : y_max + 1, x_min : x_max + 1]

    aspect = round(float(crop_w / crop_h), 3)

    # Perfil de largura em 20 fatias verticais (índice 0 = base, índice 19 = topo da tampa)
    n_slices = 20
    profile: list[float] = []
    for i in range(n_slices):
        t = i / (n_slices - 1)  # 0 = base, 1 = topo
        py = int(round((1.0 - t) * (crop_h - 1)))
        row_xs = np.where(crop_mask[py])[0]
        if len(row_xs) >= 2:
            w_norm = float((row_xs[-1] - row_xs[0] + 1) / crop_w)
        else:
            w_norm = 0.25
        profile.append(round(max(0.12, min(1.0, w_norm)), 3))

    # Detecta onde começa a tampa/pescoço (procura o maior estreitamento nos 45% superiores)
    upper_start = int(n_slices * 0.55)
    neck_idx = upper_start + int(np.argmin(profile[upper_start : n_slices - 1]))
    body_top_ratio = round(max(0.55, min(0.84, neck_idx / (n_slices - 1))), 3)

    body_widths = profile[1 : max(3, neck_idx)]
    cap_widths = profile[min(n_slices - 1, neck_idx + 1) :]
    body_mean_w = float(np.mean(body_widths)) if body_widths else 0.85
    body_std_w = float(np.std(body_widths)) if body_widths else 0.05
    cap_mean_w = float(np.mean(cap_widths)) if cap_widths else 0.40

    # Classifica formato do corpo baseado na variação da silhueta
    bottom_w = float(np.mean(profile[1:4]))
    mid_w = float(np.mean(profile[5:10]))
    top_body_w = float(np.mean(profile[max(6, neck_idx - 3) : max(7, neck_idx)]))

    if body_std_w < 0.06 and aspect < 0.44:
        shape_class = "cylindrical"
    elif body_std_w < 0.075:
        shape_class = "rectangular"
    elif abs(mid_w - bottom_w) > 0.14 or abs(mid_w - top_body_w) > 0.14:
        shape_class = "curved"
    else:
        shape_class = "tapered"

    # Cores reais por região (lembrando que y=0 é topo na imagem!)
    cap_y_end = max(2, int(crop_h * (1.0 - body_top_ratio)))
    body_y_start = min(crop_h - 4, int(crop_h * (1.0 - body_top_ratio + 0.06)))
    body_y_end = min(crop_h - 1, int(crop_h * 0.88))

    cap_rgb = extract_region_color(crop_rgb, crop_mask, 0, cap_y_end)
    body_rgb = extract_region_color(crop_rgb, crop_mask, body_y_start, body_y_end)

    # Luminância do corpo define se é vidro escuro/fumê ou cristal claro
    lum = 0.299 * body_rgb[0] + 0.587 * body_rgb[1] + 0.114 * body_rgb[2]
    if lum < 0.18:
        transmission = 0.28
        is_dark = True
    elif lum < 0.42:
        transmission = 0.58
        is_dark = True
    elif lum < 0.68:
        transmission = 0.78
        is_dark = False
    else:
        transmission = 0.90
        is_dark = False

    return {
        "aspect": aspect,
        "shape_class": shape_class,
        "body_top_ratio": body_top_ratio,
        "body_mean_w": round(body_mean_w, 3),
        "cap_mean_w": round(cap_mean_w, 3),
        "profile_20": profile,
        "body_rgb": body_rgb,
        "cap_rgb": cap_rgb,
        "transmission": transmission,
        "is_dark": is_dark,
    }


def main() -> None:
    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    dna_map: dict[str, Any] = {}
    ok = 0

    for p in payload["perfumes"]:
        img_file = IMAGES_DIR / f"{p['id']}.jpg"
        if not img_file.exists():
            continue
        info = analyze_image(img_file)
        if info:
            dna_map[p["id"]] = info
            ok += 1

    DNA_OUT.write_text(json.dumps(dna_map, ensure_ascii=False), encoding="utf-8")
    print(f"DNA Visual extraído com sucesso para {ok} fotos reais -> {DNA_OUT}")

    # Resumo estatístico dos formatos detectados
    from collections import Counter

    shapes = Counter(v["shape_class"] for v in dna_map.values())
    print("Distribuição de formatos reais detectados:", dict(shapes))


if __name__ == "__main__":
    main()
