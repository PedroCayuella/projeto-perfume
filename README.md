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

## Padrão de Commits

Utilizamos **Conventional Commits** para manter o histórico claro:
- `feat:` nova funcionalidade
- `fix:` correção de bug
- `docs:` criação ou atualização de documentação
- `data:` scripts ou atualizações do pipeline de dados
- `chore:` configurações, dependências e manutenção
