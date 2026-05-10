from __future__ import annotations

from fastapi import FastAPI

from app.schemas import ChatRequest, ChatResponse
from app.service import build_response

app = FastAPI(title="SHL Assessment Recommender", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    return build_response(request.messages)
