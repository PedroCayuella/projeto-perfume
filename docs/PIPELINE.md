# Pipeline do Projeto Perfume

Este documento organiza o desenvolvimento em **fases incrementais**. A regra do projeto é simples: **cada fase termina com código funcional, documentação atualizada e commit no GitHub**.

---

## Fase 0 — Setup, Documentação e GitHub *(Concluída)*
- [x] Definir escopo, stack e arquitetura inicial
- [x] Criar documentação base (`README.md`, `docs/PIPELINE.md`, `docs/ARQUITETURA.md`)
- [x] Inicializar repositório Git local e conectar ao GitHub (`PedroCayuella/projeto-perfume`)
- [x] Primeiro commit estruturado (`chore: initial project structure and docs`)

## Fase 1 — Pipeline de Dados e Motor de Similaridade (`data/` + `backend/`)
- [ ] Baixar e inspecionar dataset aberto de perfumes (FragDB / Fragrantica / Scento)
- [ ] Limpar e normalizar notas (topo, coração, fundo), acordes principais, marca e imagem
- [ ] Gerar matriz de similaridade (TF-IDF + pesos por camada da pirâmide + similaridade de cosseno)
- [ ] Criar API inicial em **FastAPI** com endpoints:
  - `GET /perfumes` (busca e filtros por nome, marca, nota, acorde)
  - `GET /perfumes/{id}` (detalhes + tradução do perfil olfativo)
  - `GET /perfumes/{id}/similar` (top perfumes parecidos + explicação das notas em comum)
- [ ] Documentar schema de dados e endpoints da API

## Fase 2 — Site Base + Catálogo + Tradutor de Cheiro (`frontend/`)
- [ ] Inicializar app web com **React + Vite + TypeScript + Tailwind CSS**
- [ ] Tela inicial com catálogo, busca instantânea e filtros por família/acorde
- [ ] Página de detalhe do perfume com:
  - Pirâmide olfativa visual (Topo → Coração → Fundo)
  - Barras de acordes e resumo simples do perfil do cheiro
  - Seção **"Perfumes Parecidos"** com percentual de afinidade e notas em comum

## Fase 3 — Experiência 3D Giratória (`Three.js` / `React Three Fiber`)
- [ ] Integrar `@react-three/fiber` e `@react-three/drei`
- [ ] Criar componente `<PerfumeBottle3D />` interativo (rotação com mouse, zoom suave, iluminação de estúdio)
- [ ] Parametrizar o frasco conforme o perfume:
  - Cor do líquido baseada no acorde dominante (ex.: cítrico = amarelo/verde claro, âmbar/doce = dourado/âmbar, aquático = azul translúcido, amadeirado = bronze escuro)
  - Rótulo dinâmico com nome e marca do perfume
  - Variações de silhueta de frasco (clássico retangular, cilíndrico, minimalista)
- [ ] Permitir alternar entre **Modelo 3D** e **Foto real** (quando disponível no catálogo)

## Fase 4 — Grafo de Conexões + Prateleira Pessoal + Recomendações
- [ ] Visualização interativa de **grafo de conexões** ("mapa de laços" entre perfumes)
- [ ] Funcionalidade **"Minha Prateleira"** (salvar perfumes que você possui ou favoritou)
- [ ] Recomendações personalizadas combinando os vetores de todos os perfumes da sua prateleira

## Fase 5 — Vitrine de Promoções e Evolução
- [ ] Modelar módulo de **Promoções / Ofertas** (comparação de lojas, histórico de preço ou alertas para perfumes desejados)
- [ ] Melhorias de performance, deploy (Vercel/Render ou similar) e modelos 3D `.glb` sob demanda para perfumes destaque
