# Pr.AI

A small retrieval-augmented generation (RAG) assistant that answers questions about Pradnya from a curated knowledge base. Python, FastAPI, multilingual embeddings, optional open-weight LLM.

## How it works

1. `knowledge/*.md` is split into chunks by heading. Each chunk carries example questions (`Q:` lines).
2. Chunks and example questions are embedded with `paraphrase-multilingual-MiniLM-L12-v2` (runs on CPU through fastembed, so Indonesian and English both work).
3. A question is scored against each chunk with a hybrid of three signals: similarity to the example questions, similarity to the chunk text, and BM25 keyword match.
4. If the best score is below a threshold, Pr.AI refuses instead of guessing. Otherwise it answers from the top chunks only and returns its sources.
5. If an OpenAI-compatible LLM endpoint is configured (`LLM_URL`, e.g. a self-hosted Hermes), the model phrases the answer from those chunks, streamed over SSE. Without one, or if it fails, Pr.AI falls back to extractive answers taken straight from the knowledge base.

Guards: 300 character limit, control characters stripped, per-client rate limit, CORS allowlist, prompt that treats question and context as data.

## Run

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --port 8791
    pytest -q tests
    python eval/run_eval.py questions

## Evaluation

38 questions (30 answerable, 8 off-topic or prompt-injection) in `eval/questions.jsonl`, plus 13 in `eval/heldout.jsonl`. At the shipped threshold (0.44):

- Questions set: top-1 source correct 100%, answered when answerable 100%, refused when off-topic 100%.
- Second set: top-1 100%, answered when answerable 89%, refused when off-topic 100%.

Caveat: both sets are small and written by the author. Retrieval was tuned on the first set. The second set started as a held-out check (top-1 89% before one fix), but I used one of its misses to add a knowledge chunk, so it is no longer fully held out. Treat these numbers as a regression test, not a benchmark.

## Deploy (Hugging Face Spaces, Gradio SDK)

Docker Spaces are paid-only for free accounts, so Pr.AI ships as a Gradio Space: `space_app.py` mounts a Gradio chat UI on the same FastAPI app, so `/chat` and `/health` keep working.

    ./deploy/make_space_bundle.sh /path/to/empty/dir

The script copies the app, knowledge, `space_app.py`, a runtime `requirements.txt` and a Space `README.md` (front matter `sdk: gradio`) into that folder. Push the folder to a new Gradio Space. The API only allows requests from the portfolio origin (`ALLOWED_ORIGINS`). Set `LLM_URL`, `LLM_MODEL` and `LLM_API_KEY` as Space secrets only if you host an OpenAI-compatible model; without them Pr.AI answers directly from the knowledge base.

Memory: about 640 to 680 MB at idle, so it needs more than a 512 MB free tier.

## Optional: let an LLM phrase the answer

By default Pr.AI answers with the matching knowledge text. To let a language model phrase the reply from the retrieved chunks only, set these as Space secrets (never in the repo or in browser code):

- `LLM_URL`: base URL of an OpenAI-compatible API, for example `https://api.groq.com/openai/v1`
- `LLM_MODEL`: model ID, for example `openai/gpt-oss-120b`
- `LLM_API_KEY`: the provider key
- `LLM_MAX_TOKENS` (optional, default 500) and `LLM_REASONING_EFFORT` (optional, for reasoning models)

If the provider fails, is over quota, or returns nothing, the API falls back to the knowledge text. Questions are sent to the provider, so check its data terms first. Remove `LLM_URL` to turn it off.
