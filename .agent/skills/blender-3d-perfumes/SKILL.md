---
name: blender-3d-perfumes
description: Especialista em modelagem 3D de frascos de perfume no Blender 5.3 (bpy) e integração PBR interativa no Three.js / React Three Fiber para o Projeto Perfume.
---

# Especialista 3D — Projeto Perfume (Blender + Three.js)

Use esta skill sempre que o usuário pedir para criar, refinar ou adicionar novos frascos 3D de perfume no projeto.

## Padrão Obrigatório de Geometria (Blender `bpy`)

Todo frasco-mestre em `blender/gerar_frascos_master.py` deve seguir esta hierarquia de peças nomeadas para manter compatibilidade com as animações interativas do `GlbBottleModel.tsx`:

1. **`Tampa_Frasco`** *(obrigatório)*: tampa removível posicionada sobre a válvula. O Three.js detecta este nome e anima a tampa abrindo/fechando ao clicar em **Abrir tampa** ou **✦ Borrifar**.
2. **`Valvula_Borrifador`** *(obrigatório)*: válvula metálica com orifício (`Orificio_Bico` filho dela) escondida sob a tampa. O Three.js detecta este nome e anima a válvula afundando ao borrifar.
3. **`Base_Cristal`** e **`Corpo_Vidro`**: vidro PBR com `IOR = 1.52..1.54`, `Roughness = 0.025..0.04`, `Coat Weight = 1.0`.
4. **`Liquido_Interno`**: malha ligeiramente menor dentro do vidro, colorida conforme o perfil olfativo (`perfume["visual"]["liquid"]`).
5. **`Canudo_Borrifador`**: cilindro translúcido fino interno.
6. **Tipografia 3D em Relevo**: criada com `bpy.ops.object.text_add()` + `extrude` + `bevel_depth`, convertida em malha (`bpy.ops.object.convert(target="MESH")`) antes da exportação `.glb` para nitidez infinita sem pixels borrados.

## Fluxo de Execução e Atualização

1. Edite ou adicione o novo arquétipo em `blender/gerar_frascos_master.py`.
2. Execute o Blender 5.3 em modo headless:
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python blender/gerar_frascos_master.py
   ```
3. Vincule os `.glb` com cache-busting (`?v=<mtime>`) em `data/processed/perfumes_clean.json`:
   ```powershell
   .\.venv\Scripts\python.exe data/scripts/generate_3d_glb.py --link-only
   ```
4. Salve o arquivo `.blend` mestre correspondente em `blender/<familia>_master.blend` para inspeção visual e aprendizado no Blender.
5. Faça commit em português do Brasil e `git push origin main`.
