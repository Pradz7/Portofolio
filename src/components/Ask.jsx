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

const FALLBACK =
  "This is a preview, so I can only answer the sample questions above for now. Try one of them.";

export default function Ask() {
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [value, setValue] = useState("");
  const logRef = useRef(null);
  const inputRef = useRef(null);
  const timer = useRef(null);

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
    return () => {
      document.removeEventListener("keydown", onKey);
      clearInterval(timer.current);
    };
  }, []);

  const ask = (question, answer) => {
    if (busy) return;
    setBusy(true);
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const text = answer ?? FALLBACK;
    if (reduce) {
      setMessages((m) => [...m, { r: "u", t: question }, { r: "a", t: text }]);
      setBusy(false);
      return;
    }
    setMessages((m) => [...m, { r: "u", t: question }, { r: "a", t: "", typing: true }]);
    let n = 0;
    timer.current = setInterval(() => {
      n += 2;
      const done = n >= text.length;
      setMessages((m) => {
        const next = m.slice();
        next[next.length - 1] = { r: "a", t: text.slice(0, n), typing: !done };
        return next;
      });
      if (done) {
        clearInterval(timer.current);
        setBusy(false);
      }
    }, 22);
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
          <span>sample answers</span>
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
                aria-label="Ask a question"
              />
              <button type="submit" aria-label="Send">
                ↵
              </button>
            </form>
          </div>
        </div>
      </div>
    </section>
  );
}
