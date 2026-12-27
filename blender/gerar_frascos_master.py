"""Biblioteca Profissional Blender Python (bpy) — 5 Frascos-Mestre de Alta Perfumaria.

Todos os frascos possuem peças padronizadas e separadas para interação real no Three.js:
- `Tampa_Frasco`       -> levanta e abre suavemente ao clicar em "Abrir tampa" ou "Borrifar"!
- `Valvula_Borrifador` -> fica escondida sob a tampa e afunda ao borrifar!
- `Corpo_Vidro`        -> vidro físico PBR (IOR 1.52, Transmission, Clearcoat 1.0)
- `Base_Cristal`       -> fundo espesso de cristal
- `Liquido_Interno`    -> líquido colorido separado dentro do vidro
- `Canudo_Borrifador`  -> canudo translúcido interno
- Textos em relevo 3D metálico (nitidez infinita!)

Frascos-Mestre gerados (.blend para estudo no Blender + .glb para o site):
1. Malbec        (O Boticário — todos os 13 Malbecs) -> blender/malbec_master.blend
2. Essencial     (Natura Essencial, Homem, Zaad)     -> blender/essencial_master.blend
3. Kaiak         (Natura Kaiak, Quasar, Uomini)      -> blender/kaiak_master.blend
4. Floratta      (Floratta, Lily, Luna, Eudora)      -> blender/floratta_master.blend
5. Alta Costura  (Libre, YSL, Dior, Chanel, Byredo, Top Importados) -> blender/luxo_master.blend

Uso:
  blender --background --python blender/gerar_frascos_master.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT_DIR = Path(__file__).resolve().parent.parent
CLEAN_JSON = ROOT_DIR / "data" / "processed" / "perfumes_clean.json"
MODELS_DIR = ROOT_DIR / "data" / "models"
BLENDER_DIR = ROOT_DIR / "blender"


def hex_to_rgba(hex_color: str, darken: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (0.6, 0.4, 0.2, 1.0)
    r = (int(h[0:2], 16) / 255.0) ** 2.2 * darken
    g = (int(h[2:4], 16) / 255.0) ** 2.2 * darken
    b = (int(h[4:6], 16) / 255.0) ** 2.2 * darken
    return (min(1.0, r), min(1.0, g), min(1.0, b), 1.0)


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
    coat_roughness: float = 0.04,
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
    verts: int = 64,
    bevel_w: float = 0.012,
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
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.space_character = space
    bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_atomizer_valve(z_neck_top: float, mat_metal: bpy.types.Material) -> None:
    """Cria colarinho + válvula metálica real + orifício do bico sob a tampa."""
    mat_nozzle_dot = make_mat("Bico_Atomizador", (0.04, 0.04, 0.04, 1.0), roughness=0.4)
    # Colarinho fixo
    create_cyl("Colarinho_Metal", 0.21, 0.20, 0.11, z_neck_top + 0.055, 48, 0.006, mat=mat_metal)
    # Válvula móvel (pressionável!)
    valve = create_cyl(
        "Valvula_Borrifador", 0.135, 0.135, 0.16, z_neck_top + 0.18, 48, 0.008, mat=mat_metal
    )
    # Pontinho do bico na frente (-Y)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=16,
        radius=0.024,
        depth=0.02,
        location=(0.0, -0.132, z_neck_top + 0.20),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    dot = bpy.context.active_object
    dot.name = "Orificio_Bico"
    dot.data.materials.append(mat_nozzle_dot)
    dot.parent = valve


# ==============================================================================
# 1. MESTRE MALBEC (Refinado com válvula sob a tampa removível!)
# ==============================================================================
def build_malbec(perfume: dict) -> None:
    clear_scene()
    low = perfume["name"].lower()
    if "black" in low:
        glass_c, trans, liq_c, sh_c, cap_c, ring_c, txt_c, sub = (
            (0.035, 0.03, 0.032, 1), 0.35, (0.14, 0.05, 0.02, 1), (0.02, 0.02, 0.024, 1),
            (0.025, 0.025, 0.028, 1), (0.80, 0.65, 0.34, 1), (0.88, 0.74, 0.45, 1), "BLACK"
        )
    elif "bleu" in low:
        glass_c, trans, liq_c, sh_c, cap_c, ring_c, txt_c, sub = (
            (0.12, 0.40, 0.68, 1), 0.84, (0.05, 0.26, 0.56, 1), (0.04, 0.12, 0.24, 1),
            (0.03, 0.09, 0.19, 1), (0.84, 0.88, 0.92, 1), (0.92, 0.95, 0.98, 1), "BLEU"
        )
    elif "signature" in low:
        glass_c, trans, liq_c, sh_c, cap_c, ring_c, txt_c, sub = (
            (0.28, 0.15, 0.05, 1), 0.76, (0.46, 0.24, 0.05, 1), (0.05, 0.035, 0.025, 1),
            (0.76, 0.58, 0.26, 1), (0.88, 0.70, 0.32, 1), (0.94, 0.78, 0.42, 1), "SIGNATURE"
        )
    elif "flame" in low:
        glass_c, trans, liq_c, sh_c, cap_c, ring_c, txt_c, sub = (
            (0.32, 0.05, 0.04, 1), 0.66, (0.50, 0.09, 0.03, 1), (0.04, 0.025, 0.025, 1),
            (0.035, 0.025, 0.025, 1), (0.85, 0.64, 0.28, 1), (0.92, 0.74, 0.38, 1), "FLAME"
        )
    else:
        sub = perfume["name"].upper().replace("MALBEC", "").strip()[:14] or "TRADICIONAL"
        glass_c, trans, liq_c, sh_c, cap_c, ring_c, txt_c = (
            (0.26, 0.05, 0.04, 1), 0.64, (0.40, 0.08, 0.03, 1), (0.03, 0.03, 0.035, 1),
            (0.03, 0.03, 0.035, 1), (0.80, 0.65, 0.35, 1), (0.90, 0.78, 0.50, 1)
        )

    m_glass = make_mat("Vidro_Malbec", glass_c, 0.02, 0.035, trans, 1.52, 1.0, 0.02)
    m_base = make_mat("Cristal_Base", (0.92, 0.92, 0.95, 1), 0.0, 0.04, 0.92, 1.54, 1.0)
    m_liq = make_mat("Liquido_Malbec", liq_c, 0.0, 0.08, 0.55, 1.36)
    m_sh = make_mat("Ombro_Fosco", sh_c, 0.16, 0.36, coat=0.22)
    m_cap = make_mat("Tampa_Malbec", cap_c, 0.22, 0.30, coat=0.30)
    m_ring = make_mat("Anel_Metalico", ring_c, 0.96, 0.13, coat=0.5)
    m_txt = make_mat("Letreiro_3D", txt_c, 0.92, 0.16, coat=0.6)
    m_tube = make_mat("Canudo", (0.95, 0.95, 0.98, 1), 0.0, 0.14, 0.84, 1.45)

    create_prism("Base_Cristal", 1.18, 0.68, 1.16, 0.67, 0.0, 0.24, 0.04, 5, m_base)
    create_prism("Corpo_Vidro", 1.18, 0.68, 1.05, 0.61, 0.20, 1.72, 0.058, 6, m_glass)
    create_prism("Liquido_Interno", 1.00, 0.52, 0.89, 0.46, 0.26, 1.54, 0.03, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.02, 0.02, 1.55, 1.02, 24, 0.0, mat=m_tube)
    create_prism("Ombro_Malbec", 1.07, 0.63, 0.93, 0.55, 1.70, 1.98, 0.034, 4, m_sh)
    create_cyl("Anel_Metalico", 0.265, 0.26, 0.08, 2.02, 64, 0.008, mat=m_ring)

    # Válvula metálica real escondida sob a tampa
    add_atomizer_valve(2.04, m_ring)

    # Tampa removível encaixada sobre a válvula!
    create_cyl("Tampa_Frasco", 0.275, 0.265, 0.44, 2.28, 64, 0.022, mat=m_cap)

    tilt = math.radians(88.7)
    create_text_3d("Texto_Malbec", "Malbec", 0.21, 0.009, (0.24, -0.333, 1.02), (tilt, math.radians(-90), 0), m_txt, 1.08)
    create_text_3d("Texto_Sub", sub, 0.066, 0.006, (0.37, -0.333, 1.02), (tilt, math.radians(-90), 0), m_txt, 1.25)
    create_text_3d("Texto_Marca", "oBoticário", 0.072, 0.006, (0.0, -0.343, 0.36), (tilt, 0, 0), m_txt, 1.05)


# ==============================================================================
# 2. MESTRE ESSENCIAL / ZAAD / HOMEM (Cristal Arquitetônico Pesado)
# ==============================================================================
def build_essencial(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.85)
    metal_c = hex_to_rgba(perfume["visual"]["metal"], 1.0)
    m_glass = make_mat("Vidro_Cristal", (0.96, 0.95, 0.94, 1), 0.0, 0.03, 0.94, 1.52, 1.0, 0.02)
    m_base = make_mat("Base_Cristal", (0.98, 0.97, 0.95, 1), 0.0, 0.035, 0.95, 1.54, 1.0)
    m_liq = make_mat("Liquido_Essencial", liq_c, 0.0, 0.07, 0.52, 1.36)
    m_metal = make_mat("Metal_Dourado", metal_c, 0.96, 0.14, coat=0.5)
    m_cap = make_mat("Tampa_Essencial", (0.04, 0.035, 0.035, 1), 0.35, 0.22, coat=0.45)
    m_plaque = make_mat("Placa_Frontal", (0.05, 0.045, 0.04, 1), 0.25, 0.28, coat=0.35)
    m_tube = make_mat("Canudo", (0.96, 0.96, 0.98, 1), 0.0, 0.14, 0.85, 1.45)

    create_prism("Base_Cristal", 1.38, 0.72, 1.38, 0.72, 0.0, 0.34, 0.045, 5, m_base)
    create_prism("Corpo_Vidro", 1.38, 0.72, 1.34, 0.70, 0.30, 1.82, 0.065, 6, m_glass)
    create_prism("Liquido_Interno", 1.18, 0.54, 1.15, 0.52, 0.36, 1.62, 0.03, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.02, 0.02, 1.55, 1.10, 24, 0.0, mat=m_tube)

    # Placa metálica frontal chanfrada + texto 3D
    create_prism("Placa_Rotulo", 0.86, 0.04, 0.86, 0.04, 0.72, 1.46, 0.012, 3, m_plaque)
    bpy.data.objects["Placa_Rotulo"].location.y = -0.355

    add_atomizer_valve(1.82, m_metal)
    # Tampa pesada arquitetônica removível
    create_prism("Tampa_Frasco", 0.64, 0.56, 0.60, 0.52, 1.88, 2.38, 0.032, 4, m_cap)

    short_name = perfume["name"].upper()[:16]
    house = perfume["house"].upper()[:18]
    create_text_3d("Texto_Casa", house, 0.068, 0.005, (0.0, -0.382, 1.28), (math.radians(90), 0, 0), m_metal, 1.15)
    create_text_3d("Texto_Nome", short_name, 0.095, 0.007, (0.0, -0.382, 1.06), (math.radians(90), 0, 0), m_metal, 1.04)


# ==============================================================================
# 3. MESTRE KAIAK / QUASAR / UOMINI (Esportivo com Moldura Lateral)
# ==============================================================================
def build_kaiak(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.9)
    m_glass = make_mat("Vidro_Kaiak", (0.72, 0.88, 0.96, 1), 0.0, 0.04, 0.86, 1.50, 1.0, 0.02)
    m_liq = make_mat("Liquido_Kaiak", liq_c, 0.0, 0.08, 0.55, 1.36)
    m_frame = make_mat("Moldura_Esportiva", (0.08, 0.14, 0.22, 1), 0.45, 0.30, coat=0.3)
    m_metal = make_mat("Metal_Prata", (0.85, 0.88, 0.92, 1), 0.96, 0.14, coat=0.4)
    m_tube = make_mat("Canudo", (0.96, 0.96, 0.98, 1), 0.0, 0.14, 0.85, 1.45)

    create_cyl("Base_Cristal", 0.62, 0.64, 0.24, 0.12, 64, 0.03, scale=(1.05, 0.62, 1.0), mat=m_glass)
    create_cyl("Corpo_Vidro", 0.64, 0.56, 1.62, 1.02, 64, 0.06, scale=(1.05, 0.62, 1.0), mat=m_glass)
    create_cyl("Liquido_Interno", 0.54, 0.47, 1.34, 0.96, 48, 0.02, scale=(1.04, 0.60, 1.0), mat=m_liq)
    create_cyl("Canudo_Borrifador", 0.02, 0.02, 1.55, 1.05, 24, 0.0, mat=m_tube)
    # Ombro esportivo anatômico
    create_prism("Ombro_Esportivo", 1.32, 0.46, 0.96, 0.40, 1.52, 1.88, 0.05, 5, m_frame)

    add_atomizer_valve(1.88, m_metal)
    create_cyl("Tampa_Frasco", 0.30, 0.26, 0.44, 2.12, 48, 0.03, scale=(1.15, 0.85, 1.0), mat=m_frame)

    short_name = perfume["name"].upper()[:15]
    create_text_3d("Texto_Nome", short_name, 0.11, 0.008, (0.0, -0.39, 1.06), (math.radians(90), 0, 0), m_metal, 1.08)
    create_text_3d("Texto_Casa", perfume["house"].upper()[:14], 0.065, 0.005, (0.0, -0.39, 0.78), (math.radians(90), 0, 0), m_metal, 1.18)


# ==============================================================================
# 4. MESTRE FLORATTA / LILY / LUNA / EUDORA (Cristal Lapidado + Tampa Joia)
# ==============================================================================
def build_floratta(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.95)
    m_glass = make_mat("Vidro_Joia", (0.98, 0.95, 0.96, 1), 0.0, 0.03, 0.94, 1.54, 1.0, 0.02)
    m_liq = make_mat("Liquido_Floral", liq_c, 0.0, 0.07, 0.58, 1.36)
    m_gold = make_mat("Ouro_Rose", (0.88, 0.68, 0.52, 1), 0.96, 0.12, coat=0.6)
    m_tube = make_mat("Canudo", (0.98, 0.96, 0.96, 1), 0.0, 0.14, 0.85, 1.45)

    # Corpo lapidado em 12 facetas suaves
    create_cyl("Base_Cristal", 0.56, 0.66, 0.26, 0.13, 12, 0.025, scale=(1.05, 0.78, 1.0), mat=m_glass)
    create_cyl("Corpo_Vidro", 0.66, 0.46, 1.48, 0.98, 12, 0.04, scale=(1.05, 0.78, 1.0), mat=m_glass)
    create_cyl("Liquido_Interno", 0.56, 0.39, 1.20, 0.92, 12, 0.02, scale=(1.04, 0.76, 1.0), mat=m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.48, 0.98, 20, 0.0, mat=m_tube)

    add_atomizer_valve(1.72, m_gold)

    # Tampa joia esférica dourada removível!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=0.30, location=(0.0, 0.0, 2.08))
    cap = bpy.context.active_object
    cap.name = "Tampa_Frasco"
    for p in cap.data.polygons:
        p.use_smooth = True
    cap.data.materials.append(m_gold)

    short_name = perfume["name"][:16]
    create_text_3d("Texto_Nome", short_name, 0.105, 0.007, (0.0, -0.455, 0.96), (math.radians(85), 0, 0), m_gold, 1.05)
    create_text_3d("Texto_Casa", perfume["house"].upper()[:16], 0.056, 0.005, (0.0, -0.475, 0.74), (math.radians(85), 0, 0), m_gold, 1.15)


# ==============================================================================
# 5. MESTRE ALTA COSTURA (Libre / YSL / Dior / Chanel / Importados Top)
# ==============================================================================
def build_luxo(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.92)
    m_glass = make_mat("Cristal_Luxo", (0.99, 0.98, 0.97, 1), 0.0, 0.025, 0.95, 1.52, 1.0, 0.015)
    m_liq = make_mat("Liquido_Luxo", liq_c, 0.0, 0.06, 0.56, 1.36)
    m_gold = make_mat("Ouro_Couture", (0.86, 0.69, 0.34, 1), 0.98, 0.12, coat=0.6)
    m_cap = make_mat("Tampa_Couture", (0.025, 0.024, 0.026, 1), 0.30, 0.18, coat=0.55)
    m_label = make_mat("Rotulo_Algodao", (0.94, 0.91, 0.85, 1), 0.0, 0.68)
    m_ink = make_mat("Tinta_Preta", (0.04, 0.035, 0.03, 1), 0.1, 0.25)
    m_tube = make_mat("Canudo", (0.98, 0.98, 0.99, 1), 0.0, 0.12, 0.86, 1.45)

    create_prism("Base_Cristal", 1.24, 0.66, 1.24, 0.66, 0.0, 0.32, 0.028, 5, m_glass)
    create_prism("Corpo_Vidro", 1.24, 0.66, 1.24, 0.66, 0.28, 1.84, 0.038, 5, m_glass)
    create_prism("Liquido_Interno", 1.06, 0.50, 1.06, 0.50, 0.34, 1.62, 0.02, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.56, 1.12, 24, 0.0, mat=m_tube)

    # Faixa dourada de alta costura envolvendo o pescoço
    create_cyl("Faixa_Couture", 0.27, 0.27, 0.16, 1.92, 64, 0.008, mat=m_gold)
    add_atomizer_valve(1.96, m_gold)

    # Tampa preta assimétrica de alta costura (removível!)
    cap = create_prism("Tampa_Frasco", 0.56, 0.50, 0.56, 0.50, 2.02, 2.54, 0.022, 4, m_cap)
    cap.rotation_euler = (0.0, math.radians(-8), 0.0)

    # Rótulo papel algodão + letras em relevo 3D
    lbl = create_prism("Rotulo_Frontal", 0.84, 0.02, 0.84, 0.02, 0.66, 1.48, 0.005, 2, m_label)
    lbl.location.y = -0.335

    create_text_3d("Texto_Casa", perfume["house"].upper()[:18], 0.056, 0.004, (0.0, -0.348, 1.30), (math.radians(90), 0, 0), m_ink, 1.16)
    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.10, 0.006, (0.0, -0.348, 1.06), (math.radians(90), 0, 0), m_ink, 1.05)
    create_text_3d("Texto_Conc", perfume.get("concentration_short", "EDP"), 0.048, 0.004, (0.0, -0.348, 0.82), (math.radians(90), 0, 0), m_gold, 1.2)


# ==============================================================================
# 6. MESTRE CILÍNDRICO APOTECÁRIO (Egeo, Humor, Biografia, Kriska, Byredo, Le Labo)
# ==============================================================================
def build_cilindrico(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.92)
    metal_c = hex_to_rgba(perfume["visual"]["metal"], 1.0)
    m_glass = make_mat("Vidro_Cilindrico", (0.97, 0.97, 0.98, 1), 0.0, 0.03, 0.94, 1.52, 1.0, 0.02)
    m_liq = make_mat("Liquido_Cilindrico", liq_c, 0.0, 0.07, 0.55, 1.36)
    m_metal = make_mat("Metal_Cilindrico", metal_c, 0.95, 0.14, coat=0.5)
    m_cap = make_mat("Tampa_Cilindrica", (0.03, 0.03, 0.035, 1), 0.25, 0.30, coat=0.35)
    m_label = make_mat("Rotulo_Papel", (0.95, 0.93, 0.88, 1), 0.0, 0.72)
    m_ink = make_mat("Tinta_Escura", (0.05, 0.045, 0.04, 1), 0.12, 0.25)
    m_tube = make_mat("Canudo", (0.96, 0.96, 0.98, 1), 0.0, 0.14, 0.85, 1.45)

    create_cyl("Base_Cristal", 0.54, 0.56, 0.24, 0.12, 64, 0.03, mat=m_glass)
    create_cyl("Corpo_Vidro", 0.56, 0.56, 1.48, 0.96, 64, 0.05, mat=m_glass)
    create_cyl("Ombro_Vidro", 0.56, 0.24, 0.24, 1.78, 64, 0.04, mat=m_glass)
    create_cyl("Liquido_Interno", 0.48, 0.48, 1.26, 0.92, 48, 0.02, mat=m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.56, 1.02, 20, 0.0, mat=m_tube)

    # Faixa de rótulo frontal elegante
    lbl = create_prism("Rotulo_Frontal", 0.72, 0.02, 0.72, 0.02, 0.58, 1.36, 0.004, 2, m_label)
    lbl.location.y = -0.565

    add_atomizer_valve(1.88, m_metal)
    create_cyl("Tampa_Frasco", 0.27, 0.27, 0.48, 2.16, 64, 0.025, mat=m_cap)

    create_text_3d("Texto_Casa", perfume["house"].upper()[:16], 0.052, 0.004, (0.0, -0.578, 1.18), (math.radians(90), 0, 0), m_ink, 1.15)
    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.088, 0.006, (0.0, -0.578, 0.96), (math.radians(90), 0, 0), m_ink, 1.05)


# ==============================================================================
# 7. MESTRE CLÁSSICO FRANCÊS (Shalimar, Guerlain, Granado, Phebo, Avatim)
# ==============================================================================
def build_classico(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.9)
    m_glass = make_mat("Vidro_Classico", (0.99, 0.97, 0.93, 1), 0.0, 0.03, 0.94, 1.54, 1.0, 0.02)
    m_liq = make_mat("Liquido_Classico", liq_c, 0.0, 0.06, 0.55, 1.36)
    m_gold = make_mat("Ouro_Classico", (0.85, 0.68, 0.30, 1), 0.97, 0.12, coat=0.6)
    m_cap = make_mat("Tampa_Cristal", (0.12, 0.24, 0.48, 1), 0.05, 0.06, 0.72, 1.52, 1.0)
    m_tube = make_mat("Canudo", (0.98, 0.97, 0.95, 1), 0.0, 0.14, 0.85, 1.45)

    # Pedestal + corpo acinturado clássico
    create_cyl("Base_Cristal", 0.50, 0.34, 0.28, 0.14, 48, 0.025, scale=(1.1, 0.72, 1.0), mat=m_glass)
    create_cyl("Corpo_Vidro", 0.38, 0.66, 0.78, 0.66, 48, 0.05, scale=(1.1, 0.72, 1.0), mat=m_glass)
    create_cyl("Corpo_Superior", 0.66, 0.32, 0.68, 1.38, 48, 0.05, scale=(1.1, 0.72, 1.0), mat=m_glass)
    create_cyl("Liquido_Interno", 0.52, 0.48, 0.96, 0.94, 40, 0.02, scale=(1.08, 0.70, 1.0), mat=m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.45, 0.98, 20, 0.0, mat=m_tube)

    add_atomizer_valve(1.70, m_gold)
    # Tampa em leque de cristal azulado removível!
    create_cyl("Tampa_Frasco", 0.22, 0.44, 0.50, 2.02, 32, 0.025, scale=(1.25, 0.42, 1.0), mat=m_cap)

    create_text_3d("Texto_Nome", perfume["name"][:14], 0.10, 0.007, (0.0, -0.47, 1.04), (math.radians(90), 0, 0), m_gold, 1.06)
    create_text_3d("Texto_Casa", perfume["house"].upper()[:16], 0.055, 0.005, (0.0, -0.46, 0.82), (math.radians(90), 0, 0), m_gold, 1.15)


# ==============================================================================
# 8. MESTRE NOTURNO / MONOLITO (Sauvage, Bleu, Empire, Oud, Couro/Noite)
# ==============================================================================
def build_noturno(perfume: dict) -> None:
    clear_scene()
    liq_c = hex_to_rgba(perfume["visual"]["liquid"], 0.65)
    m_glass = make_mat("Vidro_Obsidian", (0.04, 0.045, 0.06, 1), 0.05, 0.03, 0.45, 1.54, 1.0, 0.02)
    m_liq = make_mat("Liquido_Noturno", liq_c, 0.0, 0.08, 0.45, 1.36)
    m_metal = make_mat("Metal_Champagne", (0.84, 0.70, 0.42, 1), 0.97, 0.13, coat=0.6)
    m_cap = make_mat("Tampa_Monolito", (0.02, 0.02, 0.025, 1), 0.40, 0.18, coat=0.55)
    m_tube = make_mat("Canudo", (0.85, 0.85, 0.90, 1), 0.0, 0.14, 0.75, 1.45)

    create_prism("Base_Cristal", 1.28, 0.62, 1.28, 0.62, 0.0, 0.28, 0.025, 4, m_glass)
    create_prism("Corpo_Vidro", 1.28, 0.62, 1.28, 0.62, 0.24, 1.84, 0.035, 5, m_glass)
    create_prism("Liquido_Interno", 1.08, 0.46, 1.08, 0.46, 0.30, 1.62, 0.02, 3, m_liq)
    create_cyl("Canudo_Borrifador", 0.018, 0.018, 1.56, 1.10, 20, 0.0, mat=m_tube)

    # Filete metálico vertical de luxo na lateral direita
    strip = create_prism("Filete_Metal", 0.045, 0.64, 0.045, 0.64, 0.18, 1.82, 0.008, 2, m_metal)
    strip.location.x = 0.56

    add_atomizer_valve(1.84, m_metal)
    create_prism("Tampa_Frasco", 0.52, 0.50, 0.52, 0.50, 1.90, 2.42, 0.02, 4, m_cap)

    create_text_3d("Texto_Casa", perfume["house"].upper()[:16], 0.058, 0.005, (-0.06, -0.318, 1.32), (math.radians(90), 0, 0), m_metal, 1.18)
    create_text_3d("Texto_Nome", perfume["name"].upper()[:14], 0.10, 0.007, (-0.06, -0.318, 1.04), (math.radians(90), 0, 0), m_metal, 1.08)


def classify_master(perfume: dict) -> str | None:
    name = perfume["name"].lower()
    house = perfume["house"].lower()
    fam = (perfume.get("family") or "").lower()
    times = [t.lower() for t in perfume.get("times_of_day", [])]

    if "malbec" in name:
        return "malbec"
    if any(k in name for k in ("essencial", "zaad", "homem", "coffee", "connection", "arbo")):
        return "essencial"
    if any(k in name for k in ("kaiak", "quasar", "uomini", "biografia", "portiolli")):
        return "kaiak"
    if any(k in name for k in ("floratta", "lily", "luna", "elysée", "elysee", "glamour", "ilía", "ilia")) or "eudora" in house:
        return "floratta"
    if any(k in name for k in ("egeo", "humor", "kriska", "nativa spa")) or any(
        h in house for h in ("byredo", "le labo", "diptyque", "jo malone")
    ):
        return "cilindrico"
    if any(k in name for k in ("shalimar", "jicky", "insolence", "mitsouko")) or any(
        h in house for h in ("guerlain", "granado", "phebo", "avatim")
    ):
        return "classico"
    if any(k in name for k in ("empire", "noir", "oud", "intense", "black", "sauvage", "bleu", "nuit")) or "leather" in fam or "night" in times:
        return "noturno"

    # Outros brasileiros populares (O Boticário, Natura, Jequiti, Hinode)
    if perfume.get("is_brazilian"):
        if perfume.get("gender_pt") == "Feminino":
            return "floratta"
        return "essencial"

    # Top 120 importados mais populares
    rank = perfume.get("popularity_rank")
    if rank is not None and rank <= 120:
        return "luxo"
    return None


BUILDERS = {
    "malbec": (build_malbec, "malbec_master.blend"),
    "essencial": (build_essencial, "essencial_master.blend"),
    "kaiak": (build_kaiak, "kaiak_master.blend"),
    "floratta": (build_floratta, "floratta_master.blend"),
    "luxo": (build_luxo, "luxo_master.blend"),
    "cilindrico": (build_cilindrico, "cilindrico_master.blend"),
    "classico": (build_classico, "classico_master.blend"),
    "noturno": (build_noturno, "noturno_master.blend"),
}


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    BLENDER_DIR.mkdir(parents=True, exist_ok=True)

    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    saved_blends: set[str] = set()
    counts: dict[str, int] = {k: 0 for k in BUILDERS}

    # Limite generoso por família (cobre ~450 perfumes em ~60 segundos!)
    max_per_family = {
        "malbec": 50,
        "essencial": 75,
        "kaiak": 60,
        "floratta": 80,
        "cilindrico": 60,
        "classico": 40,
        "noturno": 60,
        "luxo": 80,
    }

    for p in payload["perfumes"]:
        master = classify_master(p)
        if not master:
            continue
        if counts[master] >= max_per_family[master]:
            continue

        builder_fn, blend_name = BUILDERS[master]
        builder_fn(p)

        if blend_name not in saved_blends:
            if master != "malbec" or "black" in p["name"].lower():
                bpy.ops.wm.save_as_mainfile(filepath=str(BLENDER_DIR / blend_name))
                saved_blends.add(blend_name)

        out_glb = MODELS_DIR / f"{p['id']}.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            export_materials="EXPORT",
            export_yup=True,
        )
        counts[master] += 1

    print("Geração Blender concluída! Modelos por família:", counts, "| Total:", sum(counts.values()))


if __name__ == "__main__":
    main()
