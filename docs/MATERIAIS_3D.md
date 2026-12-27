# Catálogo de Materiais PBR e Frascos-Mestre 3D (v3)

Este documento registra a pesquisa visual (análise direta das fotos em `data/images/`) e de mercado (sites oficiais e comunidades de perfumaria) usada para modelar os **14 Frascos-Mestre no Blender 5.3** com materiais PBR fiéis à vida real — superando o visual genérico de "tudo vidro transparente".

| # | Linha / Arquétipo | Arquivo `.blend` | Material Real do Corpo | Material da Tampa & Detalhes |
|---|---|---|---|---|
| 1 | **Malbec** (O Boticário) | `malbec_master.blend` | Vidro fumê/vinho/azul (`IOR 1.52`, laqueado escuro no *Black*) | Ombro fosco chanfrado + anel metálico + tampa fosca + letras verticais 3D |
| 2 | **Essencial** (Natura) | `essencial_master.blend` | Cristal pesado com frente prismática facetada | Colarinho dourado + tampa retangular larga preta fosca (`roughness 0.55`) |
| 3 | **Kaiak** (Natura) | `kaiak_master.blend` | Cilindro alto esguio em vidro translúcido turquesa/azul | Ombro arredondado em polímero fosco (`roughness 0.52`) + tampa com aba lateral |
| 4 | **Quasar** (O Boticário) | `quasar_master.blend` | Trapézio em vidro azul cobalto translúcido | Tampa retangular larga preta fosca escovada + bico integrado |
| 5 | **Zaad** (O Boticário) | `zaad_master.blend` | Cubo de cristal espesso transparente (`transmission 0.96`) | Tampa cilíndrica cromada **canelada com estrias verticais** (`metallic 0.98`) |
| 6 | **Egeo** (O Boticário) | `egeo_master.blend` | **Laca opaca acetinada** (`transmission 0`, `roughness 0.22`) em formato cantil arredondado | Tampa cilíndrica em **alumínio escovado prata** + `EGEO` em relevo na cor do frasco |
| 7 | **Humor** (Natura) | `humor_master.blend` | Garrafa alta sinuosa em **laca brilhante** vibrante + base de cristal | Tampa cilíndrica metálica laqueada na cor do frasco |
| 8 | **Lily** (O Boticário) | `lily_master.blend` | Frasco largo/baixo estilo concha de cristal + aro dourado | Válvula dourada + **borrifador de pera/bombinha vintage dourada** lateral |
| 9 | **Luna** (Natura) | `luna_master.blend` | Frasco orgânico sinuoso em **vidro jateado/fosco (`frosted`, `roughness 0.42`)** | Tampa cônica branco-perolada chanfrada no topo |
| 10 | **Floratta** (O Boticário) | `floratta_master.blend` | Disco redondo achatado em vidro translúcido pastel | Tampa acrílica translúcida baixa em formato disco (`transmission 0.85`) |
| 11 | **Eudora / Aurien** | `eudora_master.blend` | **Octógono/diamante horizontal em metal dourado/prata** (`metallic 0.94`) + laterais de vidro | Tampa horizontal metálica + colarinho translúcido |
| 12 | **1 Million** (Rabanne) | `one_million_master.blend` | **Barra de ouro maciço espelhado** (`metallic 1.0`, `roughness 0.10`) + costas de vidro escuro | Topo chanfrado metálico com bico embutido (sem tampa externa) |
| 13 | **212 VIP** (Carolina Herrera) | `capsule_212_master.blend` | **Cápsula / pílula metálica espelhada** (`metallic 0.98`, `roughness 0.12`) | Metade superior magnética removível formando cápsula perfeita |
| 14 | **Good Girl** (Carolina Herrera) | `good_girl_master.blend` | **Scarpin / salto alto** em **vidro laqueado brilhante** (`transmission 0.18`, `coat 1.0`) | **Salto agulha dourado espelhado** + topo preto laqueado |
| 15 | **Sauvage** (Dior) | `sauvage_master.blend` | Cilindro robusto em vidro azul-meia-noite profundo | **Tampa cilíndrica preta brilhante com 4 anéis horizontais gravados** |
| 16 | **Alta Costura / Libre** | `luxo_master.blend` | Cristal retangular afiado + rótulo papel algodão | Faixa dourada no pescoço + tampa preta assimétrica laqueada |

## Padronização Interativa no Three.js
Todos os modelos mantêm os nós padronizados `Tampa_Frasco` e `Valvula_Borrifador` para que **Abrir tampa** e **✦ Borrifar** continuem funcionando em 100% do catálogo.
