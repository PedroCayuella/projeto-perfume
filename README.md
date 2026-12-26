# Projeto Perfume

Plataforma web interativa para explorar perfumes, traduzir perfis olfativos para quem ainda está treinando o olfato, descobrir perfumes parecidos por meio de similaridade de notas/acordes, visualizar frascos em **3D giratório**, montar sua prateleira pessoal e acompanhar recomendações e promoções.

## Visão Geral do Projeto

- **Catálogo & Busca Inteligente**: pesquise por nome, marca, nota olfativa (ex.: baunilha, bergamota, vetiver) ou acorde (doce, fresco, amadeirado).
- **Tradutor de Cheiro**: pirâmide olfativa visual (topo, coração, fundo), barras de acordes e indicação de ocasião/clima.
- **Conexões & Perfumes Parecidos**: motor de similaridade em Python que cruza notas e acordes para traçar laços entre fragrâncias (*"Se você gosta deste, vai curtir estes"*).
- **Visualização 3D Interativa**: frasco 3D giratório no navegador (React Three Fiber / Three.js) com cor do líquido, formato e rótulo adaptados ao perfume, combinado com fotos reais.
- **Prateleira Pessoal & Recomendações**: cadastre os perfumes que você tem ou gosta para receber sugestões personalizadas.
- **Promoções & Ofertas**: vitrine de oportunidades e acompanhamento de preços (fase futura do pipeline).

## Estrutura do Repositório

```text
projeto-perfume/
├── docs/
│   ├── PIPELINE.md        # Plano de execução passo a passo (Fases 0 a 5)
│   └── ARQUITETURA.md     # Stack técnica, dados, motor de similaridade e 3D
├── data/                  # Datasets brutos e processados (CSVs/Parquet locais)
├── backend/               # API FastAPI + motor de similaridade olfativa (Python)
├── frontend/              # Aplicação Web React + TypeScript + Three.js (R3F)
├── .gitignore
└── README.md
```

## Documentação

- [Pipeline e Roadmap](docs/PIPELINE.md)
- [Arquitetura Técnica](docs/ARQUITETURA.md)

## Como Rodar Localmente

### Jeito rápido (Windows)
Dê um clique duplo em **`iniciar_projeto_perfume.bat`** na raiz do projeto. Ele sobe o backend, o frontend e abre `http://localhost:5173` automaticamente no navegador.

### Passo a passo manual

### 1. Preparar os dados (já incluído em `data/processed/`)
```powershell
python data/scripts/fetch_dataset.py
python data/scripts/clean_dataset.py
```

### 2. Subir o Backend (FastAPI — porta `8000`)
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r backend/requirements.txt
.\.venv\Scripts\uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 3. Subir o Frontend (React + Three.js — porta `5173`)
```powershell
cd frontend
npm install
npm run dev
```
Acesse `http://localhost:5173` no navegador.

## Padrão de Commits (em Português)

Utilizamos **Conventional Commits** com descrições em português do Brasil:
- `feat:` nova funcionalidade (ex.: `feat: adiciona grafo interativo de conexões`)
- `fix:` correção de bug
- `docs:` criação ou atualização de documentação
- `data:` scripts ou atualizações do pipeline de dados
- `chore:` configurações, dependências e scripts auxiliares
