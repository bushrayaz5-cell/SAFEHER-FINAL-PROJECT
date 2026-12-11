from pathlib import Path
import requests
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field

from backend.graph import analyze_route
from backend.rag import ask_documents, ingest_pdf
from backend.map_service import get_driving_route

app = FastAPI(title="SafeHer AI API", version="1.0.0")


class RouteRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=200)
    destination: str = Field(min_length=2, max_length=200)
    travel_time: str = Field(min_length=2, max_length=50)


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "SafeHer AI API"}


class MapRouteRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=200)
    destination: str = Field(min_length=2, max_length=200)


@app.post("/map-route")
async def map_route(request: MapRouteRequest):
    """Geocode two places and return an OpenStreetMap driving route."""
    try:
        return get_driving_route(request.origin, request.destination)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Map service is temporarily unavailable: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Map route error: {exc}") from exc


@app.post("/analyze")
async def analyze(request: RouteRequest):
    try:
        result = await analyze_route(request.origin, request.destination, request.travel_time)
        return {
            "report": result.get("report", ""),
            "routes": result.get("analysis", []),
            "facilities": result.get("facilities", {}),
            "data_warning": "Synthetic demo data only. Not real-time navigation or emergency information.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        result = await ask_documents(request.question)
        return {"answer": result.get("answer", "I don't know based on the uploaded documents.")}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")
    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF must be 15 MB or smaller.")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp:
            temp.write(content)
            temp_path = temp.name
        count = ingest_pdf(temp_path)
        return {"message": "PDF indexed successfully.", "pages_added": count}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()
