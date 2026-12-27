"""Biblioteca Profissional Blender 5.3 (v3) — 16 Frascos-Mestre com Materiais PBR Reais.

Diferencia materiais reais pesquisados nas fotos em data/images/ e sites oficiais:
- Vidro transparente cristal (Zaad, Libre, Floratta, Lily, Essencial)
- Vidro jateado / fosco 'frosted' (Luna)
- Laca opaca acetinada / brilhante (Egeo, Humor, Good Girl, Malbec Black)
- Metal espelhado / ouro / cromado canelado (1 Million, 212 VIP, Eudora Aurien, tampa do Zaad)
- Polímero fosco / escovado (tampas do Kaiak, Quasar, Essencial)

Todos os frascos preservam `Tampa_Frasco` e `Valvula_Borrifador` para animação no Three.js,
salvam os 16 `.blend` editáveis em `blender/` e geram todos os 2.344 `.glb` em `data/models/`.

Uso:
  blender --background --python blender/gerar_colecao_pbr_v3.py
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_JSON = ROOT_DIR / "data" / "processed" / "perfumes_clean.json"
DNA_JSON = ROOT_DIR / "data" / "processed" / "visual_dna.json"
MODELS_DIR = ROOT_DIR / "data" / "models"
BLENDER_DIR = ROOT_DIR / "blender"


def srgb_to_lin(c: float) -> float:
    return max(0.0, min(1.0, c)) ** 2.2


def rgb_lin(rgb: list[float], mult: float = 1.0) -> tuple[float, float, float, float]:
    return (
        min(1.0, srgb_to_lin(rgb[0]) * mult),
        min(1.0, srgb_to_lin(rgb[1]) * mult),
        min(1.0, srgb_to_lin(rgb[2]) * mult),
        1.0,
    )


def hex_to_srgb(hex_color: str) -> list[float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return [0.72, 0.52, 0.28]
    return [int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, names: list[str], value) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def make_mat(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.2,
    transmission: float = 0.0,
    ior: float = 1.52,
    coat: float = 0.0,
    coat_roughness: float = 0.03,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, ["Base Color"], color)
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Roughness"], roughness)
    set_bsdf(bsdf, ["Transmission Weight", "Transmission"], transmission)
    set_bsdf(bsdf, ["IOR"], ior)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_roughness)
    return mat


def create_prism(
    name: str,
    w_bot: float,
    d_bot: float,
    w_top: float,
    d_top: float,
    z_bot: float,
    z_top: float,
    bevel_w: float = 0.045,
    bevel_seg: int = 5,
    mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    wb, db = w_bot / 2.0, d_bot / 2.0
    wt, dt = w_top / 2.0, d_top / 2.0
    v = [
        bm.verts.new((-wb, -db, z_bot)),
        bm.verts.new((wb, -db, z_bot)),
        bm.verts.new((wb, db, z_bot)),
        bm.verts.new((-wb, db, z_bot)),
        bm.verts.new((-wt, -dt, z_top)),
        bm.verts.new((wt, -dt, z_top)),
        bm.verts.new((wt, dt, z_top)),
        bm.verts.new((-wt, dt, z_top)),
    ]
    bm.faces.new((v[0], v[3], v[2], v[1]))
    bm.faces.new((v[4], v[5], v[6], v[7]))
    bm.faces.new((v[0], v[1], v[5], v[4]))
    bm.faces.new((v[1], v[2], v[6], v[5]))
    bm.faces.new((v[2], v[3], v[7], v[6]))
    bm.faces.new((v[3], v[0], v[4], v[7]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = bevel_seg
        bev.limit_method = "ANGLE"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier="Bevel")
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_cyl(
    name: str,
    r1: float,
    r2: float,
    h: float,
    z_center: float,
    verts: int = 48,
    bevel_w: float = 0.014,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=verts, radius1=r1, radius2=r2, depth=h, location=(0.0, 0.0, z_center)
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 4
        bev.limit_method = "ANGLE"
        bpy.ops.object.modifier_apply(modifier="Bevel")
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_lathe(
    name: str,
    rings: list[tuple[float, float, float, float]],  # (z, rx, ry, x_offset)
    verts: int = 44,
    mat: bpy.types.Material | None = None,
) -> bpy.types.Object:
    """Cria malha revolucionada limpa (suporta curvas orgânicas e assimetria real!)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    ring_verts = []
    for z, rx, ry, x_off in rings:
        row = []
        for i in range(verts):
            a = (2.0 * math.pi * i) / verts
            row.append(bm.verts.new((math.cos(a) * rx + x_off, math.sin(a) * ry, z)))
        ring_verts.append(row)
    for r in range(len(ring_verts) - 1):
        c, n = ring_verts[r], ring_verts[r + 1]
        for i in range(verts):
            ni = (i + 1) % verts
            bm.faces.new((c[i], c[ni], n[ni], n[i]))
    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_text_3d(
    name: str,
    body: str,
    size: float,
    extrude: float,
    loc: tuple[float, float, float],
    rot: tuple[float, float, float],
    mat: bpy.types.Material,
    space: float = 1.06,
) -> bpy.types.Object:
    bpy.ops.object.text_add(location=loc, rotation=rot)
    t = bpy.context.active_object
    t.name = name
    t.data.body = body
    t.data.size = size
    t.data.extrude = extrude
    t.data.bevel_depth = extrude * 0.25
    t.data.bevel_resolution = 2
    t.data.resolution_u = 7
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.space_character = space
    bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_atomizer_valve(z_neck_top: float, mat_metal: bpy.types.Material, r: float = 0.135) -> None:
    mat_dot = make_mat("Bico_Atomizador", (0.03, 0.03, 0.03, 1.0), roughness=0.35)
    create_cyl("Colarinho_Metal", r * 1.48, r * 1.42, 0.10, z_neck_top + 0.05, 40, 0.006, mat=mat_metal)
    valve = create_cyl("Valvula_Borrifador", r, r, 0.16, z_neck_top + 0.17, 40, 0.007, mat=mat_metal)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=14,
        radius=0.022,
        depth=0.02,
        location=(0.0, -r, z_neck_top + 0.19),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    dot = bpy.context.active_object
    dot.name = "Orificio_Bico"
    dot.data.materials.append(mat_dot)
    dot.parent = valve


def extract_palette(perfume: dict, dna: dict[str, Any] | None) -> dict[str, Any]:
    if dna:
        body_rgb = dna["body_rgb"]
        cap_rgb = dna["cap_rgb"]
        trans = float(dna["transmission"])
        is_dark = bool(dna["is_dark"])
        aspect = float(dna["aspect"])
    else:
        body_rgb = hex_to_srgb(perfume["visual"]["liquid"])
        lum = 0.299 * body_rgb[0] + 0.587 * body_rgb[1] + 0.114 * body_rgb[2]
        cap_rgb = [0.06, 0.06, 0.065]
        trans = 0.84 if lum > 0.4 else 0.55
        is_dark = lum < 0.42
        aspect = 0.54

    w_scale = max(0.86, min(1.18, aspect / 0.54))
    is_cool = body_rgb[2] > body_rgb[0] + 0.07
    cap_lum = 0.299 * cap_rgb[0] + 0.587 * cap_rgb[1] + 0.114 * cap_rgb[2]
    metal_rgba = (0.86, 0.90, 0.95, 1.0) if is_cool else (0.88, 0.72, 0.34, 1.0)
    text_rgba = (
        ((0.92, 0.96, 1.0, 1.0) if is_cool else (0.94, 0.80, 0.46, 1.0))
        if is_dark
        else (0.05, 0.045, 0.04, 1.0)
    )
    return {
        "glass_rgba": rgb_lin(body_rgb, 1.12 if not is_dark else 0.92),
        "opaque_rgba": rgb_lin(body_rgb, 1.0),
        "liquid_rgba": rgb_lin(body_rgb, 0.76),
        "cap_rgba": rgb_lin(cap_rgb, 1.0),
        "cap_metallic": 0.82 if cap_lum > 0.58 else 0.20,
        "cap_roughness": 0.16 if cap_lum > 0.58 else 0.30,
        "metal_rgba": metal_rgba,
        "text_rgba": text_rgba,
        "transmission": trans,
        "is_dark": is_dark,
        "w_scale": w_scale,
    }


# ==============================================================================
# 1. MALBEC (Laqueado escuro/vinho/azul + ombro fosco + letras verticais 3D)
# ==============================================================================
def build_malbec(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    low = perfume["name"].lower()
    if "black" in low:
        sub, gc, tr, lc, cc, mc, tc = "BLACK", (0.025, 0.024, 0.026, 1), 0.18, (0.12, 0.04, 0.02, 1), (0.02, 0.02, 0.022, 1), (0.84, 0.68, 0.34, 1), (0.92, 0.78, 0.46, 1)
    elif "bleu" in low:
        sub = "ULTRA BLEU" if "ultra" in low else "BLEU"
        gc, tr, lc, cc, mc, tc = (0.10, 0.38, 0.70, 1), 0.82, (0.04, 0.24, 0.56, 1), (0.03, 0.09, 0.18, 1), (0.86, 0.90, 0.95, 1), (0.94, 0.97, 1.0, 1)
    elif "signature" in low:
        sub, gc, tr, lc, cc, mc, tc = "SIGNATURE", (0.28, 0.15, 0.05, 1), 0.74, (0.48, 0.25, 0.05, 1), (0.78, 0.60, 0.26, 1), (0.88, 0.72, 0.34, 1), (0.95, 0.80, 0.44, 1)
    else:
        sub = perfume["name"].upper().replace("MALBEC", "").strip()[:14] or "TRADICIONAL"
        gc, tr, lc, cc, mc, tc = pal["glass_rgba"], min(0.65, pal["transmission"]), pal["liquid_rgba"], (0.03, 0.028, 0.03, 1), pal["metal_rgba"], pal["text_rgba"]

    m_glass = make_mat("Vidro_Malbec", gc, 0.03, 0.035, tr, 1.52, 1.0, 0.02)
    m_base = make_mat("Cristal_Base", (0.94, 0.94, 0.96, 1), 0.0, 0.035, 0.92, 1.54, 1.0)
    m_liq = make_mat("Liquido_Malbec", lc, 0.0, 0.07, 0.55, 1.36)
    m_sh = make_mat("Ombro_Fosco", cc, 0.15, 0.42, coat=0.18)
    m_cap = make_mat("Tampa_Malbec", cc, 0.85 if "signature" in low else 0.18, 0.20 if "signature" in low else 0.38, coat=0.25)
    m_ring = make_mat("Anel_Metalico", mc, 0.97, 0.12, coat=0.6)
    m_txt = make_mat("Letreiro_3D", tc, 0.94, 0.15, coat=0.6)
    m_tube = make_mat("Canudo", (0.96, 0.96, 0.98, 1), 0.0, 0.14, 0.85, 1.45)

    create_prism("Base_Cristal", 1.18, 0.68, 1.16, 0.67, 0.0, 0.24, 0.042, 5, m_base)
    create_prism("Corpo_Vidro", 1.18, 0.68, 1.05, 0.61, 0.20, 1.72, 0.058, 6, m_glass)
    create_prism("Liquido_Interno", 1.00, 0.52, 0.89, 0.46, 0.26, 1.54, 0.03, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.019, 0.019, 1.55, 1.02, 18, 0.0, mat=m_tube)
    create_prism("Ombro_Malbec", 1.07, 0.63, 0.93, 0.55, 1.70, 1.98, 0.034, 4, m_sh)
    create_cyl("Anel_Metalico", 0.268, 0.262, 0.08, 2.02, 48, 0.008, mat=m_ring)
    add_atomizer_valve(2.04, m_ring)
    create_cyl("Tampa_Frasco", 0.278, 0.268, 0.44, 2.28, 48, 0.022, mat=m_cap)

    tilt = math.radians(88.7)
    create_text_3d("Texto_Malbec", "Malbec", 0.21, 0.009, (0.24, -0.333, 1.02), (tilt, math.radians(-90), 0), m_txt, 1.08)
    create_text_3d("Texto_Sub", sub, 0.066, 0.006, (0.37, -0.333, 1.02), (tilt, math.radians(-90), 0), m_txt, 1.24)
    create_text_3d("Texto_Marca", "oBoticário", 0.072, 0.006, (0.0, -0.343, 0.36), (tilt, 0, 0), m_txt, 1.05)


# ==============================================================================
# 2. EGEO (LACA OPACA ACETINADA — NÃO É VIDRO! Cantil arredondado + tampa alumínio)
# ==============================================================================
def build_egeo(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    # Material REAL do Egeo: laca opaca acetinada vibrante (transmission = 0!)
    m_lacquer = make_mat("Laca_Opaca_Egeo", pal["opaque_rgba"], metallic=0.05, roughness=0.24, transmission=0.0, coat=0.65, coat_roughness=0.14)
    m_alu = make_mat("Aluminio_Escovado", (0.78, 0.80, 0.83, 1), metallic=0.92, roughness=0.28, coat=0.2)
    m_accent = make_mat("Texto_Destaque", (0.96, 0.55, 0.14, 1) if pal["is_dark"] else (0.08, 0.08, 0.10, 1), metallic=0.2, roughness=0.25)

    # Corpo cantil bem arredondado em laca opaca
    create_prism("Corpo_Vidro", 1.22, 0.56, 1.22, 0.56, 0.0, 1.92, 0.24, 8, m_lacquer)
    add_atomizer_valve(1.90, m_alu, 0.13)
    create_cyl("Tampa_Frasco", 0.24, 0.24, 0.44, 2.14, 48, 0.018, mat=m_alu)

    # "EGEO" grande em alto-relevo na mesma laca do frasco + subtítulo colorido!
    sub = perfume["name"].upper().replace("EGEO", "").strip()[:14] or "DOLCE"
    create_text_3d("Texto_Egeo", "EGEO", 0.30, 0.022, (0.0, -0.282, 1.12), (math.radians(90), 0, 0), m_lacquer, 1.05)
    create_text_3d("Texto_Sub", sub, 0.075, 0.006, (0.0, -0.284, 0.62), (math.radians(90), 0, 0), m_accent, 1.18)
    create_text_3d("Texto_Casa", "oBoticário", 0.058, 0.005, (0.0, -0.284, 0.28), (math.radians(90), 0, 0), m_accent, 1.05)


# ==============================================================================
# 3. 1 MILLION (BARRA DE OURO MACIÇO ESPELHADO + COSTAS DE VIDRO ESCURO!)
# ==============================================================================
def build_one_million(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    low = perfume["name"].lower()
    gold_c = (0.82, 0.84, 0.88, 1) if "lucky" in low else (0.94, 0.74, 0.26, 1)
    m_gold = make_mat("Ouro_Macico", gold_c, metallic=1.0, roughness=0.10, coat=0.75, coat_roughness=0.04)
    m_dark_glass = make_mat("Vidro_Traseiro", (0.09, 0.04, 0.02, 1), metallic=0.04, roughness=0.05, transmission=0.45, ior=1.52, coat=1.0)
    m_engrave = make_mat("Gravacao_Ouro", (0.42, 0.30, 0.08, 1), metallic=0.95, roughness=0.26)

    # Parte traseira de vidro escuro
    back = create_prism("Corpo_Vidro", 1.16, 0.44, 1.16, 0.44, 0.0, 2.18, 0.09, 5, m_dark_glass)
    back.location.y = 0.08
    # Placa frontal espessa em barra de ouro espelhado!
    front = create_prism("Barra_Ouro_Frontal", 1.20, 0.24, 1.20, 0.24, 0.0, 2.34, 0.085, 6, m_gold)
    front.location.y = -0.14

    # Bico embutido no topo da barra de ouro
    add_atomizer_valve(2.08, m_gold, 0.10)
    # Tampa superior chanfrada metálica (levanta suavemente ao clicar em Abrir tampa!)
    cap = create_prism("Tampa_Frasco", 1.08, 0.36, 0.92, 0.26, 2.16, 2.44, 0.05, 4, m_gold)
    cap.location.y = 0.02

    create_text_3d("Texto_1", "1", 0.38, 0.012, (0.0, -0.265, 1.46), (math.radians(90), 0, 0), m_engrave, 1.0)
    create_text_3d("Texto_Million", "MILLION", 0.145, 0.008, (0.0, -0.265, 1.08), (math.radians(90), 0, 0), m_engrave, 1.12)
    create_text_3d("Texto_Casa", "paco rabanne", 0.072, 0.005, (0.0, -0.265, 0.46), (math.radians(90), 0, 0), m_engrave, 1.05)


# ==============================================================================
# 4. 212 VIP / CÁPSULA METÁLICA ESPELHADA (Pílula metálica perfeita!)
# ==============================================================================
def build_212(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    low = perfume["name"].lower()
    if "ros" in low or "sexy" in low:
        met_c = (0.92, 0.62, 0.66, 1)
    elif "black" in low or "heroes" in low:
        met_c = (0.14, 0.14, 0.16, 1)
    else:
        met_c = (0.94, 0.76, 0.30, 1)

    m_metal = make_mat("Capsula_Metalica", met_c, metallic=0.98, roughness=0.11, coat=0.7, coat_roughness=0.03)
    m_engrave = make_mat("Gravacao_212", (0.22, 0.14, 0.06, 1), metallic=0.85, roughness=0.25)

    # Metade inferior da cápsula (hemisfério inferior + cilindro)
    bot_rings = [
        (0.00, 0.04, 0.04, 0.0),
        (0.06, 0.24, 0.24, 0.0),
        (0.18, 0.40, 0.40, 0.0),
        (0.36, 0.48, 0.48, 0.0),
        (0.50, 0.50, 0.50, 0.0),
        (1.66, 0.50, 0.50, 0.0),
        (1.68, 0.46, 0.46, 0.0),
    ]
    create_lathe("Corpo_Vidro", bot_rings, 48, m_metal)
    add_atomizer_valve(1.66, m_metal, 0.13)

    # Metade superior magnética da cápsula (Tampa_Frasco removível!)
    cap_rings = [
        (1.70, 0.50, 0.50, 0.0),
        (2.04, 0.50, 0.50, 0.0),
        (2.20, 0.46, 0.46, 0.0),
        (2.34, 0.36, 0.36, 0.0),
        (2.43, 0.20, 0.20, 0.0),
        (2.48, 0.04, 0.04, 0.0),
    ]
    create_lathe("Tampa_Frasco", cap_rings, 48, m_metal)

    create_text_3d("Texto_212", "212 VIP", 0.18, 0.008, (0.0, -0.502, 1.05), (math.radians(90), math.radians(-90), 0), m_engrave, 1.12)


# ==============================================================================
# 5. GOOD GIRL (SCARPIN / SALTO ALTO LAQUEADO + SALTO AGULHA DOURADO!)
# ==============================================================================
def build_good_girl(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    low = perfume["name"].lower()
    if "very" in low or "glam" in low:
        shoe_c = (0.72, 0.03, 0.05, 1)
    elif "blush" in low:
        shoe_c = (0.94, 0.66, 0.72, 1)
    else:
        shoe_c = (0.03, 0.05, 0.18, 1)

    m_lacquer = make_mat("Vidro_Laqueado_Scarpin", shoe_c, metallic=0.05, roughness=0.04, transmission=0.18, ior=1.52, coat=1.0, coat_roughness=0.015)
    m_gold = make_mat("Salto_Ouro", (0.92, 0.74, 0.30, 1), metallic=0.98, roughness=0.10, coat=0.7)
    m_top = make_mat("Topo_Preto_Laca", (0.02, 0.02, 0.025, 1), metallic=0.15, roughness=0.12, coat=0.9)

    # Corpo curvo do scarpin (bico na esquerda -X, calcanhar subindo à direita +X)
    shoe_rings = [
        (0.00, 0.66, 0.26, -0.18),
        (0.14, 0.72, 0.28, -0.16),
        (0.32, 0.56, 0.25, -0.02),
        (0.65, 0.34, 0.22, 0.12),
        (1.15, 0.30, 0.22, 0.22),
        (1.65, 0.34, 0.24, 0.32),
        (1.98, 0.36, 0.25, 0.40),
    ]
    create_lathe("Corpo_Vidro", shoe_rings, 40, m_lacquer)

    # Salto agulha dourado fino descendo do calcanhar até o chão!
    heel = create_cyl("Salto_Agulha", 0.032, 0.11, 1.88, 0.96, 32, 0.005, mat=m_gold)
    heel.location.x = 0.56
    heel.rotation_euler = (0.0, math.radians(-5), 0.0)

    # Válvula + topo preto laqueado removível
    add_atomizer_valve(1.96, m_gold, 0.10)
    cap_rings = [
        (1.98, 0.34, 0.24, 0.40),
        (2.22, 0.28, 0.21, 0.44),
        (2.44, 0.12, 0.12, 0.46),
    ]
    create_lathe("Tampa_Frasco", cap_rings, 36, m_top)
    create_text_3d("Texto_CH", "CH", 0.11, 0.007, (0.18, -0.23, 1.22), (math.radians(90), 0, 0), m_gold, 1.05)


# ==============================================================================
# 6. LILY (CONCHA/BARCO LARGO DE CRISTAL + BOMBINHA VINTAGE DOURADA!)
# ==============================================================================
def build_lily(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Cristal_Lily", (0.98, 0.96, 0.90, 1), 0.0, 0.025, 0.94, 1.54, 1.0, 0.015)
    m_liq = make_mat("Liquido_Lily", pal["liquid_rgba"], 0.0, 0.06, 0.58, 1.36)
    m_gold = make_mat("Ouro_Lily", (0.90, 0.72, 0.28, 1), 0.97, 0.12, coat=0.65)
    m_bulb = make_mat("Bombinha_Trancada", (0.78, 0.54, 0.16, 1), 0.45, 0.52, coat=0.15)

    # Corpo largo e baixinho estilo barco/concha
    boat_rings = [
        (0.00, 0.56, 0.36, 0.0),
        (0.14, 0.72, 0.44, 0.0),
        (0.42, 0.92, 0.54, 0.0),
        (0.76, 1.02, 0.58, 0.0),
        (1.00, 0.96, 0.54, 0.0),
        (1.12, 0.62, 0.38, 0.0),
    ]
    create_lathe("Corpo_Vidro", boat_rings, 48, m_glass)
    liq_rings = [(z + 0.08, rx * 0.86, ry * 0.84, 0.0) for z, rx, ry, _ in boat_rings[1:-1]]
    create_lathe("Liquido_Interno", liq_rings, 36, m_liq)

    # Aro dourado no topo do corpo
    create_cyl("Aro_Dourado", 0.96, 0.94, 0.08, 0.96, 48, 0.01, scale=(1.02, 0.56, 1.0), mat=m_gold)
    add_atomizer_valve(1.12, m_gold, 0.16)

    # Bombinha/Pera vintage dourada ligada à válvula (identidade máxima do Lily!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=0.36, location=(-0.56, 0.0, 1.44))
    bulb = bpy.context.active_object
    bulb.name = "Tampa_Frasco"
    bulb.scale = (1.18, 0.86, 0.84)
    bpy.ops.object.transform_apply(scale=True)
    for p in bulb.data.polygons:
        p.use_smooth = True
    bulb.data.materials.append(m_bulb)

    create_text_3d("Texto_Lily", perfume["name"][:14], 0.14, 0.007, (0.0, -0.57, 0.66), (math.radians(90), 0, 0), m_gold, 1.06)


# ==============================================================================
# 7. LUNA (VIDRO JATEADO/FOSCO FROSTED + CURVA SINUOSA + TAMPA CÔNICA CHANFRADA!)
# ==============================================================================
def build_luna(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    # VIDRO JATEADO/FOSCO REAL (roughness=0.42 + transmission=0.48!)
    m_frosted = make_mat("Vidro_Jateado_Luna", pal["glass_rgba"], 0.0, 0.42, 0.48, 1.50, coat=0.25, coat_roughness=0.32)
    m_base = make_mat("Base_Cristal", (0.96, 0.94, 0.95, 1), 0.0, 0.04, 0.92, 1.54, 1.0)
    m_cap = make_mat("Tampa_Perolada", pal["cap_rgba"], 0.25, 0.20, coat=0.85, coat_roughness=0.06)
    m_gold = make_mat("Ouro_Luna", (0.86, 0.68, 0.36, 1), 0.96, 0.14, coat=0.5)

    rings = [
        (0.00, 0.36, 0.30, 0.0),
        (0.22, 0.42, 0.34, 0.02),
        (0.62, 0.54, 0.42, -0.04),
        (1.06, 0.50, 0.38, -0.06),
        (1.48, 0.38, 0.32, 0.02),
        (1.78, 0.28, 0.25, 0.03),
    ]
    create_cyl("Base_Cristal", 0.36, 0.40, 0.22, 0.11, 44, 0.02, scale=(1.0, 0.84, 1.0), mat=m_base)
    create_lathe("Corpo_Vidro", rings, 44, m_frosted)
    add_atomizer_valve(1.78, m_gold, 0.12)

    cap = create_cyl("Tampa_Frasco", 0.27, 0.20, 0.56, 2.08, 44, 0.025, scale=(1.0, 0.86, 1.0), mat=m_cap)
    cap.rotation_euler = (0.0, math.radians(-6), 0.0)

    create_text_3d("Texto_Luna", perfume["name"][:14], 0.11, 0.006, (-0.02, -0.42, 0.72), (math.radians(90), 0, 0), m_gold, 1.06)
    create_text_3d("Texto_Casa", "natura", 0.055, 0.004, (-0.02, -0.41, 0.52), (math.radians(90), 0, 0), m_gold, 1.1)


# ==============================================================================
# 8. HUMOR (GARRAFA ALTA ASSIMÉTRICA LAQUEADA BRILHANTE + BASE DE CRISTAL)
# ==============================================================================
def build_humor(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_laca = make_mat("Laca_Brilhante_Humor", pal["opaque_rgba"], 0.06, 0.08, 0.12, 1.52, coat=1.0, coat_roughness=0.02)
    m_base = make_mat("Base_Cristal", (0.96, 0.96, 0.97, 1), 0.0, 0.035, 0.94, 1.54, 1.0)
    m_cap = make_mat("Tampa_Metal_Humor", pal["cap_rgba"], 0.82, 0.18, coat=0.5)
    m_white = make_mat("Texto_Branco", (0.96, 0.96, 0.98, 1), 0.15, 0.20)

    create_cyl("Base_Cristal", 0.42, 0.44, 0.24, 0.12, 44, 0.02, mat=m_base)
    rings = [
        (0.22, 0.44, 0.36, 0.0),
        (0.66, 0.50, 0.40, -0.05),
        (1.04, 0.46, 0.36, -0.04),
        (1.38, 0.24, 0.22, 0.04),
        (1.98, 0.20, 0.20, 0.04),
    ]
    create_lathe("Corpo_Vidro", rings, 44, m_laca)
    add_atomizer_valve(1.96, m_cap, 0.11)
    cap = create_cyl("Tampa_Frasco", 0.21, 0.21, 0.36, 2.18, 44, 0.015, mat=m_cap)
    cap.location.x = 0.04

    create_text_3d("Texto_Humor", "HUMOR", 0.11, 0.006, (-0.04, -0.405, 0.84), (math.radians(90), 0, 0), m_white, 1.08)


# ==============================================================================
# 9. ZAAD (CUBO CRISTAL ESPESSO + TAMPA CROMADA CANELADA COM ESTRIAS REAIS!)
# ==============================================================================
def build_zaad(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Cristal_Zaad", (0.97, 0.97, 0.96, 1), 0.0, 0.024, 0.96, 1.54, 1.0, 0.015)
    m_liq = make_mat("Liquido_Zaad", pal["liquid_rgba"], 0.0, 0.06, 0.60, 1.36)
    m_chrome = make_mat("Cromo_Zaad", (0.88, 0.90, 0.93, 1), 0.98, 0.12, coat=0.5)
    m_ink = make_mat("Texto_Grafite", (0.28, 0.30, 0.33, 1), 0.65, 0.22)
    m_tube = make_mat("Canudo", (0.98, 0.98, 0.99, 1), 0.0, 0.12, 0.88, 1.45)

    create_prism("Base_Cristal", 1.36, 0.72, 1.36, 0.72, 0.0, 0.34, 0.04, 5, m_glass)
    create_prism("Corpo_Vidro", 1.36, 0.72, 1.36, 0.72, 0.30, 1.76, 0.045, 5, m_glass)
    create_prism("Liquido_Interno", 1.08, 0.50, 1.08, 0.50, 0.36, 1.56, 0.02, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.48, 1.04, 18, 0.0, mat=m_tube)

    add_atomizer_valve(1.76, m_chrome, 0.16)
    # Tampa cromada com estrias verticais reais (knurled!)
    cap = create_cyl("Tampa_Frasco", 0.34, 0.34, 0.52, 2.08, 48, 0.02, mat=m_chrome)
    for k in range(24):
        ang = (2.0 * math.pi * k) / 24.0
        rib = create_cyl(f"Estria_{k}", 0.018, 0.018, 0.44, 2.08, 8, 0.0, mat=m_chrome)
        rib.location.x = math.cos(ang) * 0.34
        rib.location.y = math.sin(ang) * 0.34
        rib.parent = cap

    create_text_3d("Texto_Zaad", perfume["name"].upper()[:14], 0.13, 0.006, (0.0, -0.366, 0.78), (math.radians(90), 0, 0), m_ink, 1.15)


# ==============================================================================
# 10. QUASAR (TRAPÉZIO AZUL COBALTO + TAMPA LARGA PRETA FOSCA ESCOVADA!)
# ==============================================================================
def build_quasar(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Vidro_Quasar", pal["glass_rgba"], 0.02, 0.035, max(0.68, pal["transmission"]), 1.52, 1.0, 0.02)
    m_liq = make_mat("Liquido_Quasar", pal["liquid_rgba"], 0.0, 0.07, 0.55, 1.36)
    m_matte = make_mat("Tampa_Preta_Escovada", (0.03, 0.032, 0.036, 1), 0.12, 0.58, coat=0.05)
    m_blue_dot = make_mat("Bico_Azul", (0.12, 0.58, 0.92, 1), 0.2, 0.25)

    create_prism("Corpo_Vidro", 1.34, 0.64, 1.18, 0.58, 0.0, 1.82, 0.04, 5, m_glass)
    create_prism("Liquido_Interno", 1.14, 0.48, 1.00, 0.44, 0.16, 1.66, 0.025, 3, m_liq)
    add_atomizer_valve(1.80, m_blue_dot, 0.12)
    # Tampa larga preta fosca característica do Quasar!
    create_prism("Tampa_Frasco", 1.18, 0.58, 1.12, 0.54, 1.82, 2.38, 0.025, 4, m_matte)

    create_text_3d("Texto_Quasar", "QUASAR", 0.18, 0.012, (0.34, -0.312, 0.94), (math.radians(88), math.radians(-90), 0), m_glass, 1.12)


# ==============================================================================
# 11. ESSENCIAL (BLOCO COM FACETAS GEOMÉTRICAS + TAMPA LARGA PRETA FOSCA!)
# ==============================================================================
def build_essencial(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Vidro_Essencial", pal["glass_rgba"], 0.01, 0.03, max(0.65, pal["transmission"]), 1.53, 1.0, 0.018)
    m_liq = make_mat("Liquido_Essencial", pal["liquid_rgba"], 0.0, 0.06, 0.52, 1.36)
    m_matte_cap = make_mat("Tampa_Fosca_Essencial", (0.04, 0.035, 0.032, 1), 0.08, 0.56, coat=0.08)
    m_gold = make_mat("Ouro_Essencial", pal["metal_rgba"], 0.96, 0.14, coat=0.5)
    m_tube = make_mat("Canudo", (0.96, 0.96, 0.98, 1), 0.0, 0.14, 0.85, 1.45)

    w = 1.36 * pal["w_scale"]
    create_prism("Base_Cristal", w, 0.68, w, 0.68, 0.0, 0.28, 0.03, 4, m_glass)
    create_prism("Corpo_Vidro", w, 0.68, w, 0.68, 0.24, 1.84, 0.035, 5, m_glass)
    create_prism("Liquido_Interno", w * 0.85, 0.52, w * 0.85, 0.52, 0.30, 1.66, 0.02, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.56, 1.08, 18, 0.0, mat=m_tube)

    add_atomizer_valve(1.84, m_gold, 0.16)
    # Tampa retangular bem larga preta fosca (fiel à foto do Essencial Elixir!)
    create_prism("Tampa_Frasco", 0.84, 0.52, 0.86, 0.54, 1.98, 2.48, 0.02, 4, m_matte_cap)

    create_text_3d("Texto_Nome", perfume["name"].upper()[:16], 0.082, 0.006, (0.14, -0.346, 0.56), (math.radians(90), 0, 0), m_gold, 1.06)
    create_text_3d("Texto_Casa", perfume["house"].lower()[:14], 0.054, 0.004, (0.14, -0.346, 0.72), (math.radians(90), 0, 0), m_gold, 1.08)


# ==============================================================================
# 12. KAIAK (CILINDRO ALTO ESGUIO + OMBRO FOSCO BRANCO/GRAFITE + ABA LATERAL!)
# ==============================================================================
def build_kaiak(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Vidro_Kaiak", pal["glass_rgba"], 0.01, 0.035, max(0.75, pal["transmission"]), 1.50, 1.0, 0.02)
    m_liq = make_mat("Liquido_Kaiak", pal["liquid_rgba"], 0.0, 0.06, 0.58, 1.36)
    # Ombro e tampa em polímero fosco branco/cinza (fiel à foto do Kaiak Aero!)
    m_poly = make_mat("Polimero_Fosco_Kaiak", pal["cap_rgba"], 0.04, 0.54, coat=0.12)
    m_metal = make_mat("Metal_Kaiak", (0.86, 0.90, 0.94, 1), 0.92, 0.18)
    m_white = make_mat("Texto_Kaiak", (0.96, 0.98, 1.0, 1), 0.1, 0.25)

    create_cyl("Corpo_Vidro", 0.44, 0.44, 1.84, 0.92, 48, 0.035, mat=m_glass)
    create_cyl("Liquido_Interno", 0.38, 0.38, 1.62, 0.92, 36, 0.02, mat=m_liq)
    create_cyl("Ombro_Fosco", 0.44, 0.36, 0.26, 1.94, 48, 0.04, mat=m_poly)
    add_atomizer_valve(2.04, m_metal, 0.13)

    cap = create_cyl("Tampa_Frasco", 0.28, 0.28, 0.36, 2.24, 48, 0.02, mat=m_poly)
    # Aba lateral de trava característica do Kaiak!
    tab = create_prism("Aba_Kaiak", 0.14, 0.16, 0.14, 0.16, 2.08, 2.40, 0.015, 3, m_poly)
    tab.location.x = 0.26
    tab.parent = cap

    create_text_3d("Texto_Kaiak", "KAIAK", 0.12, 0.006, (0.0, -0.446, 1.46), (math.radians(90), 0, 0), m_white, 1.08)
    sub = perfume["name"].upper().replace("KAIAK", "").strip()[:12]
    if sub:
        create_text_3d("Texto_Sub", sub, 0.068, 0.005, (0.0, -0.446, 1.28), (math.radians(90), 0, 0), m_white, 1.15)


# ==============================================================================
# 13. FLORATTA (DISCO REDONDO ACHATADO + TAMPA ACRÍLICA TRANSLÚCIDA!)
# ==============================================================================
def build_floratta(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_glass = make_mat("Vidro_Floratta", pal["glass_rgba"], 0.0, 0.03, max(0.78, pal["transmission"]), 1.52, 1.0, 0.02)
    m_liq = make_mat("Liquido_Floratta", pal["liquid_rgba"], 0.0, 0.06, 0.62, 1.36)
    m_acrylic = make_mat("Tampa_Acrilica", pal["cap_rgba"], 0.05, 0.06, 0.80, 1.49, coat=1.0)
    m_rose = make_mat("Metal_Rose", (0.88, 0.64, 0.58, 1), 0.94, 0.16, coat=0.5)

    rings = [
        (0.00, 0.46, 0.30, 0.0),
        (0.18, 0.68, 0.40, 0.0),
        (0.55, 0.90, 0.46, 0.0),
        (0.95, 0.92, 0.46, 0.0),
        (1.36, 0.76, 0.40, 0.0),
        (1.66, 0.42, 0.28, 0.0),
        (1.76, 0.24, 0.24, 0.0),
    ]
    create_lathe("Corpo_Vidro", rings, 48, m_glass)
    liq_rings = [(z + 0.06, rx * 0.86, ry * 0.84, 0.0) for z, rx, ry, _ in rings[1:-2]]
    create_lathe("Liquido_Interno", liq_rings, 36, m_liq)

    add_atomizer_valve(1.76, m_rose, 0.14)
    # Tampa acrílica baixa e larga em formato disco (fiel à foto do Floratta Blue!)
    create_cyl("Tampa_Frasco", 0.38, 0.38, 0.28, 2.10, 48, 0.028, mat=m_acrylic)

    create_text_3d("Texto_Floratta", perfume["name"].upper()[:14], 0.088, 0.006, (-0.18, -0.455, 0.62), (math.radians(90), 0, 0), m_rose, 1.08)


# ==============================================================================
# 14. EUDORA / AURIEN (DIAMANTE HORIZONTAL METÁLICO ESPELHADO!)
# ==============================================================================
def build_eudora(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    m_metal_body = make_mat("Metal_Aurien", pal["opaque_rgba"], metallic=0.92, roughness=0.16, coat=0.7)
    m_glass_side = make_mat("Vidro_Lateral", pal["liquid_rgba"], 0.0, 0.04, 0.85, 1.52, coat=1.0)
    m_chrome = make_mat("Cromo_Tampa", (0.88, 0.90, 0.94, 1), 0.97, 0.12, coat=0.5)
    m_ink = make_mat("Texto_Escuro", (0.06, 0.05, 0.04, 1), 0.2, 0.22)

    # Corpo diamante horizontal (octógono largo!)
    rings = [
        (0.00, 0.80, 0.36, 0.0),
        (0.68, 1.04, 0.44, 0.0),
        (1.34, 0.82, 0.38, 0.0),
        (1.46, 0.56, 0.30, 0.0),
    ]
    create_lathe("Corpo_Vidro", rings, 8, m_metal_body)
    create_cyl("Nucleo_Vidro", 0.72, 0.72, 1.18, 0.70, 24, 0.02, scale=(1.1, 0.52, 1.0), mat=m_glass_side)
    add_atomizer_valve(1.46, m_chrome, 0.14)

    # Tampa horizontal cilíndrica deitada (fiel à foto do Aurien Gold!)
    cap = create_cyl("Tampa_Frasco", 0.24, 0.24, 0.96, 1.88, 40, 0.025, mat=m_chrome)
    cap.rotation_euler = (0.0, math.radians(90), 0.0)

    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.11, 0.007, (0.0, -0.435, 0.82), (math.radians(90), 0, 0), m_ink, 1.06)
    create_text_3d("Texto_Casa", "Eudora", 0.064, 0.005, (0.0, -0.41, 0.38), (math.radians(90), 0, 0), m_ink, 1.08)


# ==============================================================================
# 15. SAUVAGE / NOTURNO (CILINDRO ROBUSTO AZUL-NOITE + TAMPA COM 4 ANÉIS!)
# ==============================================================================
def build_sauvage(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    low = perfume["name"].lower()
    glass_c = (0.02, 0.05, 0.14, 1) if "sauvage" in low else pal["glass_rgba"]
    m_glass = make_mat("Vidro_Sauvage", glass_c, 0.04, 0.028, min(0.55, pal["transmission"]), 1.54, 1.0, 0.015)
    m_liq = make_mat("Liquido_Sauvage", pal["liquid_rgba"], 0.0, 0.06, 0.45, 1.36)
    m_cap = make_mat("Tampa_Canelada", (0.018, 0.02, 0.032, 1), 0.35, 0.12, coat=0.95, coat_roughness=0.03)
    m_silver = make_mat("Prata_Sauvage", (0.90, 0.93, 0.96, 1), 0.96, 0.12)

    create_cyl("Corpo_Vidro", 0.62, 0.62, 1.56, 0.78, 56, 0.045, mat=m_glass)
    create_cyl("Liquido_Interno", 0.52, 0.52, 1.32, 0.80, 36, 0.02, mat=m_liq)
    add_atomizer_valve(1.56, m_silver, 0.14)

    # Tampa cilíndrica preta brilhante com 4 anéis horizontais (fiel à foto do Sauvage Elixir!)
    cap = create_cyl("Tampa_Frasco", 0.34, 0.34, 0.68, 1.96, 56, 0.02, mat=m_cap)
    for k, z_ring in enumerate((1.76, 1.90, 2.04, 2.16)):
        ring = create_cyl(f"Anel_Cap_{k}", 0.355, 0.355, 0.035, z_ring, 48, 0.008, mat=m_cap)
        ring.parent = cap

    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.11, 0.007, (0.0, -0.625, 0.96), (math.radians(90), 0, 0), m_silver, 1.12)
    create_text_3d("Texto_Casa", perfume["house"][:14], 0.072, 0.005, (0.0, -0.625, 0.52), (math.radians(90), 0, 0), m_silver, 1.06)


# ==============================================================================
# 16. ALTA COSTURA / LUXO (Cristal afiado + faixa dourada + rótulo papel algodão)
# ==============================================================================
def build_luxo(perfume: dict, dna: dict[str, Any] | None) -> None:
    clear_scene()
    pal = extract_palette(perfume, dna)
    w = 1.22 * pal["w_scale"]
    m_glass = make_mat("Cristal_Luxo", pal["glass_rgba"], 0.0, 0.024, max(0.76, pal["transmission"]), 1.52, 1.0, 0.015)
    m_liq = make_mat("Liquido_Luxo", pal["liquid_rgba"], 0.0, 0.06, 0.56, 1.36)
    m_gold = make_mat("Ouro_Couture", pal["metal_rgba"], 0.98, 0.12, coat=0.65)
    m_cap = make_mat("Tampa_Couture", pal["cap_rgba"], pal["cap_metallic"], pal["cap_roughness"], coat=0.55)
    m_label = make_mat("Rotulo_Algodao", (0.95, 0.92, 0.86, 1), 0.0, 0.68)
    m_ink = make_mat("Tinta_Preta", (0.04, 0.035, 0.03, 1), 0.1, 0.25)
    m_tube = make_mat("Canudo", (0.98, 0.98, 0.99, 1), 0.0, 0.12, 0.86, 1.45)

    create_prism("Base_Cristal", w, 0.66, w, 0.66, 0.0, 0.32, 0.028, 5, m_glass)
    create_prism("Corpo_Vidro", w, 0.66, w, 0.66, 0.28, 1.84, 0.038, 5, m_glass)
    create_prism("Liquido_Interno", w * 0.84, 0.50, w * 0.84, 0.50, 0.34, 1.62, 0.02, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.56, 1.12, 18, 0.0, mat=m_tube)

    create_cyl("Faixa_Couture", 0.27, 0.27, 0.16, 1.92, 48, 0.008, mat=m_gold)
    add_atomizer_valve(1.96, m_gold, 0.135)

    cap = create_prism("Tampa_Frasco", 0.56, 0.50, 0.56, 0.50, 2.02, 2.54, 0.022, 4, m_cap)
    cap.rotation_euler = (0.0, math.radians(-7), 0.0)

    lbl = create_prism("Rotulo_Frontal", min(0.86, w * 0.68), 0.02, min(0.86, w * 0.68), 0.02, 0.66, 1.48, 0.005, 2, m_label)
    lbl.location.y = -0.335

    create_text_3d("Texto_Casa", perfume["house"].upper()[:17], 0.054, 0.004, (0.0, -0.348, 1.30), (math.radians(90), 0, 0), m_ink, 1.15)
    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.096, 0.006, (0.0, -0.348, 1.06), (math.radians(90), 0, 0), m_ink, 1.05)
    create_text_3d("Texto_Conc", perfume.get("concentration_short", "EDP"), 0.046, 0.004, (0.0, -0.348, 0.82), (math.radians(90), 0, 0), m_gold, 1.18)


def pick_master(perfume: dict, dna: dict[str, Any] | None) -> str:
    name = perfume["name"].lower()
    house = perfume["house"].lower()

    if "malbec" in name:
        return "malbec"
    if "egeo" in name:
        return "egeo"
    if "1 million" in name or "one million" in name:
        return "one_million"
    if "212" in name:
        return "212"
    if "good girl" in name:
        return "good_girl"
    if "lily" in name and "botic" in house:
        return "lily"
    if "luna" in name and "natura" in house:
        return "luna"
    if "humor" in name and "natura" in house:
        return "humor"
    if "zaad" in name:
        return "zaad"
    if "quasar" in name:
        return "quasar"
    if "essencial" in name or "homem" in name:
        return "essencial"
    if "kaiak" in name:
        return "kaiak"
    if "floratta" in name:
        return "floratta"
    if "eudora" in house:
        return "eudora"
    if "sauvage" in name or "empire" in name:
        return "sauvage"
    if "libre" in name or "yves saint laurent" in house:
        return "luxo"

    # Roteamento inteligente pelo DNA real da foto
    if dna:
        sc = dna["shape_class"]
        if dna["is_dark"] and sc == "cylindrical":
            return "sauvage"
        if sc == "cylindrical":
            return "kaiak" if perfume.get("is_brazilian") else "212"
        if sc == "curved":
            return "luna" if perfume.get("gender_pt") == "Feminino" else "floratta"
        if dna["is_dark"]:
            return "essencial"
        if sc == "tapered":
            return "quasar" if perfume.get("gender_pt") == "Masculino" else "humor"
        return "zaad" if perfume.get("gender_pt") == "Masculino" else "luxo"

    return "floratta" if perfume.get("gender_pt") == "Feminino" else "luxo"


BUILDERS = {
    "malbec": (build_malbec, "malbec_master.blend"),
    "egeo": (build_egeo, "egeo_master.blend"),
    "one_million": (build_one_million, "one_million_master.blend"),
    "212": (build_212, "capsule_212_master.blend"),
    "good_girl": (build_good_girl, "good_girl_master.blend"),
    "lily": (build_lily, "lily_master.blend"),
    "luna": (build_luna, "luna_master.blend"),
    "humor": (build_humor, "humor_master.blend"),
    "zaad": (build_zaad, "zaad_master.blend"),
    "quasar": (build_quasar, "quasar_master.blend"),
    "essencial": (build_essencial, "essencial_master.blend"),
    "kaiak": (build_kaiak, "kaiak_master.blend"),
    "floratta": (build_floratta, "floratta_master.blend"),
    "eudora": (build_eudora, "eudora_master.blend"),
    "sauvage": (build_sauvage, "sauvage_master.blend"),
    "luxo": (build_luxo, "luxo_master.blend"),
}


def main() -> None:
    t0 = time.time()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    BLENDER_DIR.mkdir(parents=True, exist_ok=True)

    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    dna_map: dict[str, Any] = json.loads(DNA_JSON.read_text(encoding="utf-8")) if DNA_JSON.exists() else {}
    perfumes = payload["perfumes"]

    saved_blends: set[str] = set()
    counts: dict[str, int] = {k: 0 for k in BUILDERS}

    print(f"Gerando TODOS os {len(perfumes)} frascos PBR v3 (16 Frascos-Mestre de Materiais Reais)...")

    for idx, p in enumerate(perfumes, 1):
        pid = p["id"]
        dna = dna_map.get(pid)
        master = pick_master(p, dna)
        builder_fn, blend_name = BUILDERS[master]

        builder_fn(p, dna)

        if blend_name not in saved_blends:
            if master != "malbec" or "black" in p["name"].lower():
                bpy.ops.wm.save_as_mainfile(filepath=str(BLENDER_DIR / blend_name))
                saved_blends.add(blend_name)

        out_glb = MODELS_DIR / f"{pid}.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            export_materials="EXPORT",
            export_yup=True,
        )

        mtime = int(out_glb.stat().st_mtime)
        p["model_url"] = f"/models/{pid}.glb?v={mtime}"
        p["model_style"] = master
        counts[master] += 1

        if idx % 250 == 0 or idx == len(perfumes):
            print(f"  Progresso: {idx}/{len(perfumes)} ({time.time() - t0:.1f}s)")

    payload["stats"]["total_with_3d_models"] = len(perfumes)
    payload["stats"]["master_styles_count"] = len(BUILDERS)
    CLEAN_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Concluído! Distribuição PBR v3:", counts, f"| Tempo: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
