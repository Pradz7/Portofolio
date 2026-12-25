import { useEffect, useRef, useState } from "react";

const QUESTIONS = [
  {
    q: "Which stack does Pradnya use?",
    a: "Pradnya works across mobile, web, and backend. Mobile: Kotlin, Jetpack Compose, Swift, Flutter, and React Native. Web: TypeScript, React, Next.js, and Laravel. AI: Python, Gemini, Flask, and FastAPI.",
  },
  {
    q: "Is Pradnya open to work?",
    a: "Yes, Pradnya is open to opportunities. You can reach out through the contact form at the bottom of this page.",
  },
];

const API = import.meta.env.VITE_PRAI_URL || "https://pradd-pr-ai.hf.space/chat";
const REPO = "https://github.com/Pradz7/Portofolio/tree/main/pr-ai";

const OFFLINE =
  "Pr.AI is not reachable right now. Try one of the sample questions above, or use the contact form at the bottom of this page.";

async function streamAnswer(question, onText, signal) {
  const res = await fetch(API, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!res.body) throw new Error("no stream");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let text = "";
  let sources = [];
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop();
    for (const event of events) {
      if (!event.startsWith("data: ")) continue;
      const data = JSON.parse(event.slice(6));
      if (data.t) {
        text += data.t;
        onText(text);
      }
      if (data.done) sources = data.sources || [];
    }
  }
  if (!text) throw new Error("empty answer");
  return { text, sources };
}

export default function Ask() {
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [value, setValue] = useState("");
  const logRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "/" && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) {
        e.preventDefault();
        inputRef.current?.focus({ preventScroll: true });
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const ask = async (question, sample) => {
    if (busy) return;
    setBusy(true);
    setMessages((m) => [...m, { r: "u", t: question }, { r: "a", t: "", typing: true }]);
    const update = (patch) =>
      setMessages((m) => {
        const next = m.slice();
        next[next.length - 1] = { ...next[next.length - 1], ...patch };
        return next;
      });
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 75000);
    try {
      const { text, sources } = await streamAnswer(question, (t) => update({ t }), controller.signal);
      update({ t: text, typing: false, src: sources.map((x) => x.heading).join(" · ") });
    } catch {
      update({ t: sample ?? OFFLINE, typing: false, src: "" });
    } finally {
      clearTimeout(timeout);
      setBusy(false);
    }
  };

  const submit = (e) => {
    e.preventDefault();
    const v = value.trim();
    if (!v) return;
    setValue("");
    ask(v, null);
  };

  const open = messages.length > 0;

  return (
    <section className="blk" id="ask">
      <div className="lab">
        In [~/ask] <span># chat Pr.AI --about pradnya</span>
      </div>
      <div className="p">
        <h2>
          <span>~/pr.ai</span>
          <span>RAG · Python · FastAPI</span>
        </h2>
        <div className="chat">
          <div className="chips">
            {QUESTIONS.map((item) => (
              <button type="button" key={item.q} onClick={() => ask(item.q, item.a)}>
                {item.q}
              </button>
            ))}
          </div>
          <div className={"cbox" + (open ? " open" : "")}>
            <div className={"log" + (open ? " open" : "")} ref={logRef} aria-live="polite">
              {messages.map((m, i) => (
                <div key={i} className={"msg " + m.r + (m.typing ? " t" : "")}>
                  {m.t}
                  {m.src ? <span className="srcs">Sources: {m.src}</span> : null}
                </div>
              ))}
            </div>
            <form className="inp" onSubmit={submit}>
              <input
                ref={inputRef}
                value={value}
                onChange={(e) => setValue(e.target.value)}
                autoComplete="off"
                placeholder="Ask anything about Pradnya..."
                maxLength={300}
                aria-label="Ask a question"
              />
              <button type="submit" aria-label="Send">
                ↵
              </button>
            </form>
          </div>
          <p className="built">
            Built with Python, FastAPI and retrieval-augmented generation.{" "}
            <a href={REPO} target="_blank" rel="noreferrer">
              View source
            </a>
          </p>
        </div>
      </div>
    </section>
  );
}
