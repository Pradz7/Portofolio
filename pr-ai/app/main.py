import json
import os
from collections.abc import Iterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from . import guard, llm
from .rag import Index

ANSWER_THRESHOLD = float(os.getenv("ANSWER_THRESHOLD", "0.44"))
ALLOWED_ORIGINS = [o for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:4173,https://pradnya-portofolio.vercel.app").split(",") if o]
CLOSE_RATIO = float(os.getenv("CLOSE_RATIO", "0.9"))
MAX_CONTEXT_CHUNKS = 2
TRUST_PROXY = os.getenv("TRUST_PROXY", "1" if os.getenv("SPACE_ID") else "0") == "1"

state: dict = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    state.setdefault("index", Index())
    state.setdefault("limiter", guard.RateLimiter(max_requests=int(os.getenv("RATE_LIMIT", "8"))))
    yield


app = FastAPI(title="Pr.AI", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["POST", "GET"], allow_headers=["Content-Type"])


class ChatRequest(BaseModel):
    question: str


def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def client_key(request: Request) -> str:
    if TRUST_PROXY and request.headers.get("x-forwarded-for"):
        return request.headers["x-forwarded-for"].split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def refuse(kind: str, language: str, status: int = 200) -> StreamingResponse:
    message = guard.MESSAGES[language][kind]

    def body() -> Iterator[str]:
        yield sse({"t": message})
        yield sse({"done": True, "refused": True, "sources": []})

    return StreamingResponse(body(), media_type="text/event-stream", status_code=status)


@app.get("/health")
def health():
    return {"ok": True, "llm": llm.llm_configured(), "chunks": len(state["index"].chunks)}


def resolve(question: str):
    results = state["index"].search(question, k=3, lang=guard.detect_language(question))
    if results[0][0] < ANSWER_THRESHOLD:
        return None, []
    top_score = results[0][0]
    chunks = [chunk for score, chunk in results if score >= top_score * CLOSE_RATIO][:MAX_CONTEXT_CHUNKS]
    return chunks, [{"source": c.source, "heading": c.heading} for c in chunks]


def answer_pieces(question: str, chunks) -> Iterator[str]:
    streamed = False
    if llm.llm_configured():
        try:
            for piece in llm.stream_llm(question, chunks):
                streamed = True
                yield piece
        except Exception:
            if streamed:
                return
    if not streamed:
        text = llm.extractive_answer(state["index"], question, chunks)
        for i in range(0, len(text), 24):
            yield text[i : i + 24]


@app.post("/chat")
def chat(body: ChatRequest, request: Request):
    question = guard.clean_question(body.question)
    language = guard.detect_language(question)
    if not question:
        return refuse("empty", language, 400)
    if len(question) > guard.MAX_QUESTION_CHARS:
        return refuse("too_long", language, 400)
    if not state["limiter"].allow(client_key(request)):
        return refuse("rate_limited", language, 429)

    chunks, sources = resolve(question)
    if chunks is None:
        return refuse("off_topic", language)

    def body() -> Iterator[str]:
        for piece in answer_pieces(question, chunks):
            yield sse({"t": piece})
        yield sse({"done": True, "refused": False, "sources": sources})

    return StreamingResponse(body(), media_type="text/event-stream")
