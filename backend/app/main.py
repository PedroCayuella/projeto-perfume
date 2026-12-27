"""API FastAPI do Projeto Perfume."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.similarity import PerfumeEngine

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DATA_PATH = DATA_DIR / "processed" / "perfumes_clean.json"
IMAGES_DIR = DATA_DIR / "images"
MODELS_DIR = DATA_DIR / "models"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Projeto Perfume API",
    description="API de catálogo olfativo, tradutor de cheiro e motor de similaridade de perfumes.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")
app.mount("/models", StaticFiles(directory=str(MODELS_DIR)), name="models")

engine = PerfumeEngine(DATA_PATH)


class ShelfRequest(BaseModel):
    perfume_ids: list[str]
    limit: int = 8


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "total_perfumes": len(engine.perfumes), "stats": engine.stats}


@app.get("/filters")
def get_filters() -> dict[str, Any]:
    return {
        "families": engine.families,
        "characters": engine.characters,
        "houses": engine.houses,
        "seasons": ["Primavera", "Verão", "Outono", "Inverno"],
        "times_of_day": ["Dia", "Fim de tarde", "Noite"],
    }


@app.get("/perfumes")
def list_perfumes(
    q: str | None = Query(default=None, description="Busca por nome, marca, nota ou acorde"),
    family: str | None = Query(default=None),
    character: str | None = Query(default=None),
    house: str | None = Query(default=None),
    season: str | None = Query(default=None),
    time_of_day: str | None = Query(default=None, description="Filtrar por uso: Dia, Fim de tarde ou Noite"),
    only_brazilian: bool = Query(default=False, description="Filtrar apenas perfumes nacionais"),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    return engine.search(
        q=q,
        family=family,
        character=character,
        house=house,
        season=season,
        time_of_day=time_of_day,
        only_brazilian=only_brazilian,
        limit=limit,
        offset=offset,
    )


@app.get("/compare")
def compare_perfumes(
    a: str = Query(..., description="ID do primeiro perfume"),
    b: str = Query(..., description="ID do segundo perfume"),
) -> dict[str, Any]:
    result = engine.compare(a, b)
    if not result:
        raise HTTPException(status_code=404, detail="Um ou ambos os perfumes não foram encontrados")
    return result


@app.get("/perfumes/{perfume_id}")
def get_perfume(perfume_id: str) -> dict[str, Any]:
    perfume = engine.get_by_id(perfume_id)
    if not perfume:
        raise HTTPException(status_code=404, detail="Perfume não encontrado")
    return perfume


@app.get("/perfumes/{perfume_id}/similar")
def get_similar_perfumes(
    perfume_id: str,
    limit: int = Query(default=8, ge=1, le=20),
) -> dict[str, Any]:
    perfume = engine.get_by_id(perfume_id)
    if not perfume:
        raise HTTPException(status_code=404, detail="Perfume não encontrado")
    return {
        "source": {"id": perfume["id"], "name": perfume["name"], "house": perfume["house"]},
        "similar": engine.get_similar(perfume_id, limit=limit),
    }


@app.post("/perfumes/batch")
def get_perfumes_batch(payload: ShelfRequest) -> dict[str, Any]:
    items = []
    for pid in payload.perfume_ids:
        p = engine.get_by_id(pid)
        if p:
            items.append(p)
    return {"items": items}


@app.post("/recommendations/shelf")
def recommend_for_shelf(payload: ShelfRequest) -> dict[str, Any]:
    return {
        "shelf_count": len(payload.perfume_ids),
        "recommendations": engine.recommend_from_shelf(payload.perfume_ids, limit=payload.limit),
    }
