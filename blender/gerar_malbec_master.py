"""Script Blender Python (bpy) — Frasco-Mestre 3D Profissional da Linha Malbec (O Boticário).

Cria um modelo 3D real de estúdio de produto com:
- Corpo de vidro arquitetônico levemente afunilado com chanfros suaves (Bevel + Smooth Shading)
- Base espessa de cristal e líquido interno colorido separado
- Canudo interno visível através do vidro
- Ombro escultural característico da linha Malbec + anel metálico polido + tampa fosca chanfrada
- Tipografia 3D REAL em relevo metálico (Malbec + versão + oBoticário) — nitidez infinita!

Exporta:
- blender/malbec_master.blend (para abrir, estudar e editar no Blender)
- data/models/<perfume_id>.glb (para todos os Malbecs do catálogo!)

Uso:
  blender --background --python blender/gerar_malbec_master.py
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
BLEND_OUT = ROOT_DIR / "blender" / "malbec_master.blend"


# Paletas reais fiéis a cada variação da linha Malbec
MALBEC_VARIANTS = {
    "black": {
        "subtitle": "BLACK",
        "glass_color": (0.04, 0.035, 0.035, 1.0),
        "transmission": 0.35,
        "liquid_color": (0.12, 0.05, 0.02, 1.0),
        "shoulder_color": (0.025, 0.025, 0.028, 1.0),
        "cap_color": (0.03, 0.03, 0.032, 1.0),
        "ring_color": (0.78, 0.63, 0.34, 1.0),
        "text_color": (0.86, 0.72, 0.44, 1.0),
    },
    "bleu": {
        "subtitle": "BLEU",
        "glass_color": (0.14, 0.42, 0.68, 1.0),
        "transmission": 0.82,
        "liquid_color": (0.06, 0.28, 0.56, 1.0),
        "shoulder_color": (0.05, 0.14, 0.25, 1.0),
        "cap_color": (0.04, 0.11, 0.21, 1.0),
        "ring_color": (0.82, 0.86, 0.90, 1.0),
        "text_color": (0.90, 0.94, 0.98, 1.0),
    },
    "club intenso": {
        "subtitle": "CLUB INTENSO",
        "glass_color": (0.18, 0.04, 0.03, 1.0),
        "transmission": 0.58,
        "liquid_color": (0.34, 0.07, 0.03, 1.0),
        "shoulder_color": (0.03, 0.03, 0.035, 1.0),
        "cap_color": (0.035, 0.035, 0.04, 1.0),
        "ring_color": (0.76, 0.78, 0.82, 1.0),
        "text_color": (0.90, 0.90, 0.92, 1.0),
    },
    "flame": {
        "subtitle": "FLAME",
        "glass_color": (0.32, 0.05, 0.04, 1.0),
        "transmission": 0.65,
        "liquid_color": (0.48, 0.09, 0.03, 1.0),
        "shoulder_color": (0.05, 0.03, 0.03, 1.0),
        "cap_color": (0.04, 0.03, 0.03, 1.0),
        "ring_color": (0.85, 0.64, 0.28, 1.0),
        "text_color": (0.92, 0.72, 0.36, 1.0),
    },
    "signature": {
        "subtitle": "SIGNATURE",
        "glass_color": (0.28, 0.15, 0.05, 1.0),
        "transmission": 0.75,
        "liquid_color": (0.46, 0.24, 0.05, 1.0),
        "shoulder_color": (0.06, 0.04, 0.03, 1.0),
        "cap_color": (0.76, 0.58, 0.26, 1.0),
        "ring_color": (0.88, 0.70, 0.32, 1.0),
        "text_color": (0.92, 0.76, 0.42, 1.0),
    },
    "magnetic": {
        "subtitle": "MAGNETIC",
        "glass_color": (0.16, 0.18, 0.24, 1.0),
        "transmission": 0.55,
        "liquid_color": (0.22, 0.20, 0.28, 1.0),
        "shoulder_color": (0.05, 0.06, 0.08, 1.0),
        "cap_color": (0.06, 0.07, 0.09, 1.0),
        "ring_color": (0.82, 0.84, 0.88, 1.0),
        "text_color": (0.88, 0.90, 0.94, 1.0),
    },
    "noir": {
        "subtitle": "NOIR",
        "glass_color": (0.06, 0.05, 0.07, 1.0),
        "transmission": 0.40,
        "liquid_color": (0.18, 0.06, 0.12, 1.0),
        "shoulder_color": (0.025, 0.025, 0.03, 1.0),
        "cap_color": (0.03, 0.03, 0.035, 1.0),
        "ring_color": (0.80, 0.80, 0.84, 1.0),
        "text_color": (0.90, 0.90, 0.94, 1.0),
    },
    "default": {
        "subtitle": "MALBEC",
        "glass_color": (0.30, 0.07, 0.05, 1.0),
        "transmission": 0.68,
        "liquid_color": (0.42, 0.09, 0.04, 1.0),
        "shoulder_color": (0.04, 0.03, 0.03, 1.0),
        "cap_color": (0.04, 0.035, 0.035, 1.0),
        "ring_color": (0.80, 0.64, 0.34, 1.0),
        "text_color": (0.88, 0.74, 0.46, 1.0),
    },
}


def pick_variant(perfume_name: str) -> dict:
    low = perfume_name.lower()
    for key, cfg in MALBEC_VARIANTS.items():
        if key != "default" and key in low:
            return cfg
    sub = perfume_name.upper().replace("MALBEC", "").strip() or "TRADICIONAL"
    cfg = MALBEC_VARIANTS["default"].copy()
    cfg["subtitle"] = sub[:16]
    return cfg


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf_input(bsdf, names: list[str], value) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def make_pbr_material(
    name: str,
    color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.2,
    transmission: float = 0.0,
    ior: float = 1.52,
    coat: float = 0.0,
    coat_roughness: float = 0.05,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    set_bsdf_input(bsdf, ["Base Color"], color)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
    set_bsdf_input(bsdf, ["IOR"], ior)
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_roughness)
    return mat


def create_tapered_prism(
    name: str,
    w_bottom: float,
    d_bottom: float,
    w_top: float,
    d_top: float,
    z_bottom: float,
    z_top: float,
    bevel_width: float = 0.045,
    bevel_segments: int = 5,
) -> bpy.types.Object:
    """Cria um corpo arquitetônico levemente afunilado com chanfro suave real."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    wb, db = w_bottom / 2.0, d_bottom / 2.0
    wt, dt = w_top / 2.0, d_top / 2.0

    v0 = bm.verts.new((-wb, -db, z_bottom))
    v1 = bm.verts.new((wb, -db, z_bottom))
    v2 = bm.verts.new((wb, db, z_bottom))
    v3 = bm.verts.new((-wb, db, z_bottom))

    v4 = bm.verts.new((-wt, -dt, z_top))
    v5 = bm.verts.new((wt, -dt, z_top))
    v6 = bm.verts.new((wt, dt, z_top))
    v7 = bm.verts.new((-wt, dt, z_top))

    bm.faces.new((v0, v3, v2, v1))  # base
    bm.faces.new((v4, v5, v6, v7))  # topo
    bm.faces.new((v0, v1, v5, v4))  # frente (-Y)
    bm.faces.new((v1, v2, v6, v5))  # direita (+X)
    bm.faces.new((v2, v3, v7, v6))  # trás (+Y)
    bm.faces.new((v3, v0, v4, v7))  # esquerda (-X)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = bevel_width
    bev.segments = bevel_segments
    bev.limit_method = "ANGLE"

    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Bevel")
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def create_cylinder(
    name: str,
    radius_bottom: float,
    radius_top: float,
    height: float,
    z_center: float,
    vertices: int = 64,
    bevel_width: float = 0.015,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=height,
        location=(0.0, 0.0, z_center),
    )
    obj = bpy.context.active_object
    obj.name = name
    if bevel_width > 0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 4
        bev.limit_method = "ANGLE"
        bpy.ops.object.modifier_apply(modifier="Bevel")
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def create_3d_text(
    name: str,
    body: str,
    size: float,
    extrude: float,
    location: tuple[float, float, float],
    rotation: tuple[float, float, float],
    material: bpy.types.Material,
    align_x: str = "CENTER",
    space_character: float = 1.05,
) -> bpy.types.Object:
    bpy.ops.object.text_add(location=location, rotation=rotation)
    txt = bpy.context.active_object
    txt.name = name
    txt.data.body = body
    txt.data.size = size
    txt.data.extrude = extrude
    txt.data.bevel_depth = extrude * 0.25
    txt.data.bevel_resolution = 2
    txt.data.align_x = align_x
    txt.data.align_y = "CENTER"
    txt.data.space_character = space_character

    # Converte o texto vetorial em malha 3D real para exportar perfeitamente em .glb
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.active_object
    mesh_obj.data.materials.append(material)
    return mesh_obj


def build_malbec_bottle(variant: dict) -> None:
    clear_scene()

    # Materiais PBR de estúdio
    mat_glass = make_pbr_material(
        "Vidro_Malbec",
        color=variant["glass_color"],
        metallic=0.02,
        roughness=0.04,
        transmission=variant["transmission"],
        ior=1.52,
        coat=1.0,
        coat_roughness=0.02,
    )
    mat_crystal_base = make_pbr_material(
        "Cristal_Base",
        color=(0.92, 0.92, 0.94, 1.0),
        metallic=0.0,
        roughness=0.05,
        transmission=0.92,
        ior=1.54,
        coat=1.0,
    )
    mat_liquid = make_pbr_material(
        "Liquido_Malbec",
        color=variant["liquid_color"],
        metallic=0.0,
        roughness=0.08,
        transmission=0.55,
        ior=1.36,
    )
    mat_shoulder = make_pbr_material(
        "Ombro_Fosco",
        color=variant["shoulder_color"],
        metallic=0.18,
        roughness=0.38,
        coat=0.2,
    )
    mat_cap = make_pbr_material(
        "Tampa_Malbec",
        color=variant["cap_color"],
        metallic=0.22,
        roughness=0.32,
        coat=0.28,
    )
    mat_ring = make_pbr_material(
        "Anel_Metalico",
        color=variant["ring_color"],
        metallic=0.96,
        roughness=0.14,
        coat=0.5,
    )
    mat_text = make_pbr_material(
        "Letreiro_3D_Metal",
        color=variant["text_color"],
        metallic=0.92,
        roughness=0.18,
        coat=0.6,
    )
    mat_tube = make_pbr_material(
        "Canudo_Interno",
        color=(0.95, 0.95, 0.98, 1.0),
        roughness=0.15,
        transmission=0.82,
        ior=1.45,
    )

    # 1. Base pesada de cristal (0.00 -> 0.24)
    base_glass = create_tapered_prism(
        "Base_Cristal",
        w_bottom=1.18, d_bottom=0.68,
        w_top=1.16, d_top=0.67,
        z_bottom=0.0, z_top=0.24,
        bevel_width=0.04, bevel_segments=5,
    )
    base_glass.data.materials.append(mat_crystal_base)

    # 2. Corpo principal de vidro levemente cônico (0.20 -> 1.72)
    body_glass = create_tapered_prism(
        "Corpo_Vidro",
        w_bottom=1.18, d_bottom=0.68,
        w_top=1.06, d_top=0.62,
        z_bottom=0.20, z_top=1.72,
        bevel_width=0.055, bevel_segments=6,
    )
    body_glass.data.materials.append(mat_glass)

    # 3. Líquido interno separado (0.26 -> 1.54)
    liquid = create_tapered_prism(
        "Liquido_Interno",
        w_bottom=1.00, d_bottom=0.52,
        w_top=0.90, d_top=0.47,
        z_bottom=0.26, z_top=1.54,
        bevel_width=0.03, bevel_segments=3,
    )
    liquid.data.materials.append(mat_liquid)

    # 4. Canudo interno do borrifador
    tube = create_cylinder(
        "Canudo_Borrifador",
        radius_bottom=0.022, radius_top=0.022,
        height=1.55, z_center=1.02,
        vertices=24, bevel_width=0.0,
    )
    tube.data.materials.append(mat_tube)

    # 5. Ombro arquitetônico escuro característico do Malbec (1.70 -> 1.98)
    shoulder = create_tapered_prism(
        "Ombro_Malbec",
        w_bottom=1.08, d_bottom=0.64,
        w_top=0.94, d_top=0.56,
        z_bottom=1.70, z_top=1.98,
        bevel_width=0.032, bevel_segments=4,
    )
    shoulder.data.materials.append(mat_shoulder)

    # 6. Anel metálico brilhante entre o ombro e a tampa (1.98 -> 2.08)
    ring = create_cylinder(
        "Anel_Metalico",
        radius_bottom=0.265, radius_top=0.26,
        height=0.10, z_center=2.03,
        vertices=64, bevel_width=0.008,
    )
    ring.data.materials.append(mat_ring)

    # 7. Tampa cilíndrica pesada fosca (2.08 -> 2.48)
    cap = create_cylinder(
        "Tampa_Malbec",
        radius_bottom=0.275, radius_top=0.265,
        height=0.40, z_center=2.28,
        vertices=64, bevel_width=0.022,
    )
    cap.data.materials.append(mat_cap)

    # 8. Tipografia 3D REAL em relevo metálico na face frontal (-Y)
    # Face frontal vai de y = -0.34 (base) até y = -0.31 (topo), inclinação ~ -0.02 rad
    tilt_x = math.radians(88.8)

    # "Malbec" vertical elegante no lado direito (assinatura visual do Malbec!)
    create_3d_text(
        name="Texto_Malbec",
        body="Malbec",
        size=0.21,
        extrude=0.009,
        location=(0.24, -0.335, 1.02),
        rotation=(tilt_x, math.radians(-90), 0.0),
        material=mat_text,
        space_character=1.08,
    )

    # Subtítulo da variação (ex: BLACK, BLEU, CLUB INTENSO) paralelo ao Malbec
    create_3d_text(
        name="Texto_Variacao",
        body=variant["subtitle"],
        size=0.068,
        extrude=0.006,
        location=(0.37, -0.335, 1.02),
        rotation=(tilt_x, math.radians(-90), 0.0),
        material=mat_text,
        space_character=1.28,
    )

    # Marca "oBoticário" discreta na base frontal
    create_3d_text(
        name="Texto_Marca",
        body="oBoticário",
        size=0.072,
        extrude=0.006,
        location=(0.0, -0.345, 0.36),
        rotation=(tilt_x, 0.0, 0.0),
        material=mat_text,
        space_character=1.05,
    )


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)

    payload = json.loads(CLEAN_JSON.read_text(encoding="utf-8"))
    malbecs = [p for p in payload["perfumes"] if "malbec" in p["name"].lower()]
    print(f"Gerando modelos 3D profissionais no Blender para {len(malbecs)} perfumes da linha Malbec...")

    saved_blend = False
    for p in malbecs:
        variant = pick_variant(p["name"])
        build_malbec_bottle(variant)

        # Salva o arquivo .blend mestre (Malbec Black) para o usuário abrir e estudar no Blender
        if not saved_blend and "black" in p["name"].lower():
            bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
            print(f"  Arquivo mestre salvo: {BLEND_OUT}")
            saved_blend = True

        out_glb = MODELS_DIR / f"{p['id']}.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(out_glb),
            export_format="GLB",
            export_materials="EXPORT",
            export_yup=True,
        )
        size_kb = out_glb.stat().st_size / 1024
        print(f"  OK -> {out_glb.name} ({size_kb:.0f} KB)")

    if not saved_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))


if __name__ == "__main__":
    main()
