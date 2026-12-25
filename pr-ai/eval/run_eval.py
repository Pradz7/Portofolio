import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.guard import detect_language  # noqa: E402
from app.rag import Index  # noqa: E402


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate(index: Index, rows: list[dict], threshold: float) -> dict:
    answerable = [r for r in rows if r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"]]
    hit1 = hit3 = answered = 0
    for r in answerable:
        results = index.search(r["q"], k=3, lang=detect_language(r["q"]))
        if results[0][1].source in r["sources"]:
            hit1 += 1
        if any(c.source in r["sources"] for _, c in results):
            hit3 += 1
        if results[0][0] >= threshold:
            answered += 1
    refused = sum(1 for r in unanswerable if index.search(r["q"], k=1, lang=detect_language(r["q"]))[0][0] < threshold)
    return {
        "threshold": threshold,
        "n_answerable": len(answerable),
        "n_unanswerable": len(unanswerable),
        "hit@1": hit1 / len(answerable),
        "hit@3": hit3 / len(answerable),
        "answered_when_answerable": answered / len(answerable),
        "refused_when_unanswerable": refused / len(unanswerable),
    }


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "questions"
    rows = load(ROOT / "eval" / f"{name}.jsonl")
    index = Index()
    print("threshold  hit@1  hit@3  answers-valid  refuses-offtopic")
    best = None
    for t in [x / 100 for x in range(20, 62, 4)]:
        m = evaluate(index, rows, t)
        print(f"{t:9.2f}  {m['hit@1']:.2f}   {m['hit@3']:.2f}   {m['answered_when_answerable']:.2f}           {m['refused_when_unanswerable']:.2f}")
        score = m["answered_when_answerable"] + m["refused_when_unanswerable"]
        if best is None or score > best[0]:
            best = (score, t)
    print("best threshold:", best[1])
    print("\nmisses (top-1 source not expected):")
    for r in rows:
        if r["answerable"]:
            s, c = index.search(r["q"], k=1, lang=detect_language(r["q"]))[0]
            if c.source not in r["sources"]:
                print(f"  {r['q']!r} -> {c.source}/{c.heading} ({s:.2f}), expected {r['sources']}")


if __name__ == "__main__":
    main()
