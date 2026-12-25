import gradio as gr

try:
    import spaces
except ImportError:
    spaces = None

from app import guard
from app.main import answer_pieces, app as api, resolve, state


def respond(message, history):
    question = guard.clean_question(message)
    language = guard.detect_language(question)
    if not question:
        yield guard.MESSAGES[language]["empty"]
        return
    if len(question) > guard.MAX_QUESTION_CHARS:
        yield guard.MESSAGES[language]["too_long"]
        return
    if not state["limiter"].allow("gradio-ui"):
        yield guard.MESSAGES[language]["rate_limited"]
        return
    chunks, sources = resolve(question)
    if chunks is None:
        yield guard.MESSAGES[language]["off_topic"]
        return
    text = ""
    for piece in answer_pieces(question, chunks):
        text += piece
        yield text
    labels = ", ".join(f"{s['source']} / {s['heading']}" for s in sources)
    yield f"{text}\n\n_Sources: {labels}_"


if spaces is not None:

    @spaces.GPU
    def gpu_probe():
        return None


demo = gr.ChatInterface(
    respond,
    title="Pr.AI",
    description="Ask about Pradnya's background, skills, projects and experience. Answers come only from a curated knowledge base (RAG).",
    examples=["What tech stack does Pradnya use?", "Tell me about TrainWise", "Is Pradnya open to work?"],
)

app = gr.mount_gradio_app(api, demo, path="/", ssr_mode=False)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=7860)
