# Arquitetura Técnica

## Stack Recomendada

| Camada | Tecnologia | Motivo |
| :--- | :--- | :--- |
| **Frontend Web** | React + Vite + TypeScript + Tailwind CSS | Rápido de desenvolver, tipado e ótimo para interfaces ricas |
| **3D Interativo** | Three.js via **React Three Fiber** (`@react-three/fiber` + `@react-three/drei`) | Muito mais simples que Three.js puro; permite montar o frasco 3D como componentes React |
| **Backend & ML** | Python 3.11 + FastAPI + scikit-learn + pandas | Ecossistema ideal para tratamento de datasets e cálculo de similaridade olfativa |
| **Banco de Dados** | SQLite (MVP) → PostgreSQL / Supabase (evolução) | Zero configuração no início, fácil de migrar depois |
| **Versionamento** | Git + GitHub (`PedroCayuella/projeto-perfume`) | Histórico limpo com commits semânticos e documentação contínua |

---

## Como o 3D vai funcionar (sem complicação)

Como você nunca trabalhou com Three.js, usar **React Three Fiber (R3F)** é o melhor caminho:
1. Em vez de escrever dezenas de linhas imperativas configurando cena, câmera e loop de renderização, o R3F permite declarar `<Canvas>`, luzes, `<OrbitControls />` (para girar com o mouse) e as peças do frasco (vidro, líquido, borrifador, tampa e rótulo) como componentes React normais.
2. **Frasco Paramétrico**: cada perfume do banco alimenta o componente 3D com `nome`, `marca`, `corDoLiquido` (derivada dos acordes principais) e `estiloDoFrasco`. Assim, **100% do catálogo** já ganha um frasco 3D giratório imediatamente.
3. **Evolução para `.glb`**: no futuro, perfumes específicos podem carregar arquivos `.glb` escaneados/gerados por IA usando o mesmo componente 3D.

---

## Como o Motor de Similaridade vai funcionar

Cada perfume será representado por um vetor ponderado:
- **Acordes principais**: peso alto (definem a impressão geral do cheiro)
- **Notas de coração e fundo**: peso médio-alto (o que fica na pele por horas)
- **Notas de topo**: peso menor (evaporam nos primeiros minutos)

A distância entre dois perfumes é calculada por **similaridade de cosseno**, retornando:
- Score de afinidade (0% a 100%)
- Lista de **notas e acordes em comum** (para explicar *por que* eles se parecem)

---

## Fluxo de Trabalho no GitHub

1. Trabalhar fase por fase seguindo [PIPELINE.md](PIPELINE.md).
2. A cada entrega concluída:
   - Atualizar o checklist em `docs/PIPELINE.md`.
   - Atualizar `README.md` / `docs/` se algo na arquitetura mudou.
   - Fazer commit semântico e `git push` para manter o GitHub sempre sincronizado.
