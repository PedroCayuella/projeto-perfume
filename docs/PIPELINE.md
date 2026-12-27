# Pipeline do Projeto Perfume

Este documento organiza o desenvolvimento em **fases incrementais**. A regra do projeto é simples: **cada fase termina com código funcional, documentação atualizada e commit no GitHub**.

---

## Fase 0 — Setup, Documentação e GitHub *(Concluída)*
- [x] Definir escopo, stack e arquitetura inicial
- [x] Criar documentação base (`README.md`, `docs/PIPELINE.md`, `docs/ARQUITETURA.md`)
- [x] Inicializar repositório Git local e conectar ao GitHub (`PedroCayuella/projeto-perfume`)
- [x] Primeiro commit estruturado (`chore: initial project structure and docs`)

## Fase 1 — Pipeline de Dados e Motor de Similaridade (`data/` + `backend/`) *(Concluída)*
- [x] Baixar e inspecionar dataset aberto de perfumes (Scento CC BY 4.0 — 1.479 perfumes)
- [x] Auditar qualidade, limpar e normalizar notas (com fallback seguro para 91 perfumes sem pirâmide), concentrações, traduções PT-BR e atributos visuais 3D (`data/scripts/clean_dataset.py`)
- [x] Gerar motor de similaridade (TF-IDF ponderado por camada da pirâmide + similaridade de cosseno em `backend/app/similarity.py`)
- [x] Criar API inicial em **FastAPI** com endpoints:
  - `GET /perfumes` (busca e filtros por nome, marca, nota, acorde, família e estação)
  - `GET /perfumes/{id}` (detalhes + tradução do perfil olfativo)
  - `GET /perfumes/{id}/similar` (top perfumes parecidos + explicação das notas em comum)
  - `POST /recommendations/shelf` (recomendações personalizadas para a prateleira)
- [x] Documentar schema de dados e endpoints da API

## Fase 2 — Site Base + Catálogo + Tradutor de Cheiro (`frontend/`) *(Concluída)*
- [x] Inicializar app web com **React + Vite + TypeScript + Tailwind CSS**
- [x] Tela inicial com catálogo, busca instantânea e filtros por família/estação
- [x] Painel de detalhe do perfume com:
  - Pirâmide olfativa visual (Topo → Coração → Fundo)
  - Tags de acordes e resumo simples do perfil do cheiro
  - Seção **"Laços Olfativos — Perfumes Parecidos"** com percentual de afinidade e notas em comum

## Fase 3 — Experiência 3D Giratória (`Three.js` / `React Three Fiber`) *(Concluída)*
- [x] Integrar `@react-three/fiber` e `@react-three/drei`
- [x] Criar componente `<PerfumeBottle3D />` interativo (rotação 360° com mouse, zoom suave, vidro físico `MeshPhysicalMaterial`, iluminação de estúdio HDRI)
- [x] Parametrizar o frasco conforme o perfume:
  - Cor do líquido baseada na família olfativa
  - Rótulo dinâmico em alta resolução com nome, marca, família e concentração
  - 3 silhuetas de frasco (retangular, cilíndrico e arredondado) + canudo interno + válvula metálica
- [x] Permitir alternar entre **Modelo 3D** e **Escultura 3D** (com 1.650 fotos reais baixadas e DNA visual extraído)

## Fase 3.5 — Modelagem 3D PBR Real no Blender 5.3 (`blender/` + `docs/MATERIAIS_3D.md`) *(Concluída)*
- [x] Pesquisa visual em `data/images/` e referências oficiais/fóruns de perfumaria para mapear materiais reais de cada linha (`docs/MATERIAIS_3D.md`)
- [x] Criação de **16 Frascos-Mestre PBR v3** no Blender 5.3 (`blender/gerar_colecao_pbr_v3.py`), substituindo vidro genérico por materiais reais:
  - Ouro espelhado (`1 Million`), cápsula metálica (`212 VIP`), laca opaca acetinada (`Egeo`), scarpin laqueado com salto agulha dourado (`Good Girl`), vidro jateado/fosco (`Luna`), cristal com pêra vintage (`Lily`), cristal com tampa cromada recartilhada (`Zaad`), cristal cobalto (`Quasar`), cristal + tampa fosca (`Essencial`), vidro + polímero esportivo (`Kaiak`), disco + acrílico translúcido (`Floratta`), metal facetado (`Eudora`), vidro noturno (`Sauvage`), cristal lapidado (`Malbec`), laca brilhante (`Humor`) e cristal PBR arquitetônico (`Luxo`)
- [x] Exportação automatizada de todos os **2.344 modelos `.glb`** com peças animadas (`Tampa_Frasco` e `Valvula_Borrifador`) e cache-busting (`?v=<mtime>`)
- [x] Exibição do selo de acabamento PBR real diretamente no Estúdio 3D (`PerfumeBottle3D.tsx`)

## Fase 4 — Grafo de Conexões + Prateleira Pessoal + Recomendações *(Em andamento)*
- [ ] Visualização interativa de **grafo de conexões** ("mapa de laços" visual em rede entre perfumes)
- [x] Funcionalidade **"Minha Prateleira"** (salvar perfumes que você possui ou favoritou)
- [x] Recomendações personalizadas combinando os vetores de todos os perfumes da sua prateleira

## Fase 5 — Vitrine de Promoções e Evolução
- [ ] Modelar módulo de **Promoções / Ofertas** (comparação de lojas, histórico de preço ou alertas para perfumes desejados)
- [ ] Melhorias de performance, deploy (Vercel/Render ou similar) e modelos 3D `.glb` sob demanda para perfumes destaque
