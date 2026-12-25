import hashlib
import math
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "knowledge"
CACHE_DIR = ROOT / ".cache"
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
WEIGHTS = {"question": 0.55, "dense": 0.25, "lexical": 0.20}


TITLES = {
    "profile": "Profile",
    "experience": "Work experience and internships",
    "stack": "Tech stack, programming languages and skills",
    "projects": "Projects and portfolio",
    "education": "Education and university",
    "contact": "Contact, hiring and social links",
    "about-pr-ai": "About the Pr.AI assistant",
    "recruiter": "Recruiter questions: availability, salary, visa, goals, strengths",
}

TITLES_ID = {
    "profile": "Profil",
    "experience": "Pengalaman kerja dan magang",
    "stack": "Teknologi, bahasa pemrograman dan skill",
    "projects": "Proyek dan portofolio",
    "education": "Pendidikan dan universitas",
    "contact": "Kontak, perekrutan dan tautan sosial",
    "about-pr-ai": "Tentang asisten Pr.AI",
    "recruiter": "Pertanyaan recruiter: ketersediaan, gaji, visa, tujuan, kelebihan",
}

STOPWORDS = set(
    "a an the of to in on at for with and or is are was were be been do does did has have had he his him she her they their "
    "i you your we it its this that these those what which who whom how when where why can could would should will about "
    "tell me show any anything some there here from by as if so than then too very just also pradnya made mas prabawa "
    "apa siapa bagaimana kenapa mengapa dimana kapan bisa apakah yang dan dengan untuk kamu anda dia nya ini itu di ke dari "
    "pada oleh atau juga sudah pernah sedang lagi saja ada adalah saat saya aku mau tentang ceritakan".split()
)

GLOSSARY = {
    "teknologi": "technology stack tools",
    "dikuasai": "skills knows uses",
    "pengalaman": "experience work internship",
    "kerja": "work job experience",
    "magang": "internship intern work",
    "kuliah": "study university education",
    "kampus": "university education",
    "jurusan": "major study education",
    "proyek": "projects built",
    "tinggal": "based location live",
    "mencari": "open looking hiring",
    "membuat": "built created by",
    "hubungi": "contact reach",
    "lulus": "graduate graduation",
    "bahasa": "languages",
    "dikerjakan": "work do does",
}


def to_third_person(text: str) -> str:
    text = re.sub(r"\b(yourself|you|kamu|anda|dirimu|engkau)\b", "Pradnya", text, flags=re.I)
    return re.sub(r"\byour\b", "Pradnya's", text, flags=re.I)


def expand_query(text: str) -> str:
    text = to_third_person(text)
    extra = [GLOSSARY[w] for w in re.findall(r"[a-zA-Z]+", text.lower()) if w in GLOSSARY]
    return text + " " + " ".join(extra) if extra else text


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9\+\#\.]+", text.lower()) if t not in STOPWORDS and len(t) > 1]


@dataclass(frozen=True)
class Chunk:
    id: str
    source: str
    heading: str
    text: str
    questions: tuple[str, ...] = ()
    lang: str = "en"

    @property
    def embed_text(self) -> str:
        titles = TITLES_ID if self.lang == "id" else TITLES
        return f"{titles.get(self.source, self.source)}. {self.heading}. {self.text}"


def load_chunks(directory: Path = KNOWLEDGE_DIR, lang: str = "en") -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(directory.glob("*.md")):
        title = path.stem
        heading = None
        body: list[str] = []

        def flush():
            if heading and body:
                text = " ".join(l.strip() for l in body if l.strip() and not l.startswith("Q:"))
                questions = tuple(l[2:].strip() for l in body if l.startswith("Q:"))
                chunks.append(Chunk(f"{lang}:{path.stem}#{len(chunks)}", title, heading, text, questions, lang))

        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                flush()
                heading = line[3:].strip()
                body = []
            elif line.startswith("# "):
                continue
            elif heading is not None:
                body.append(line)
        flush()
    return chunks


class Embedder:
    def __init__(self, model_name: str = MODEL_NAME):
        CACHE_DIR.mkdir(exist_ok=True)
        self.model_name = model_name
        self.model = TextEmbedding(model_name=model_name, cache_dir=str(CACHE_DIR / "models"))

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = np.array(list(self.model.embed(texts)), dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.clip(norms, 1e-9, None)


class Index:
    def __init__(self, embedder: Embedder | None = None, directory: Path = KNOWLEDGE_DIR):
        self.embedder = embedder or Embedder()
        self.chunks = load_chunks(directory) + load_chunks(directory / "id", "id")
        if not self.chunks:
            raise ValueError(f"no knowledge found in {directory}")
        self.vectors = self._load_or_build()

    def _fingerprint(self) -> str:
        digest = hashlib.sha256(self.embedder.model_name.encode())
        for chunk in self.chunks:
            digest.update(chunk.embed_text.encode())
            digest.update("|".join(chunk.questions).encode())
        return digest.hexdigest()[:16]

    def _load_or_build(self) -> np.ndarray:
        cache = CACHE_DIR / f"index-{self._fingerprint()}.npz"
        self.q_owner = np.array([i for i, c in enumerate(self.chunks) for _ in c.questions], dtype=int)
        questions = [q for c in self.chunks for q in c.questions]
        if cache.exists():
            data = np.load(cache)
            self.q_vectors = data["q"]
            return data["c"]
        vectors = self.embedder.encode([c.embed_text for c in self.chunks])
        self.q_vectors = self.embedder.encode(questions) if questions else np.zeros((0, vectors.shape[1]), dtype=np.float32)
        CACHE_DIR.mkdir(exist_ok=True)
        np.savez(cache, c=vectors, q=self.q_vectors)
        return vectors

    def _build_lexical(self) -> None:
        self.docs = [tokenize(c.embed_text) for c in self.chunks]
        self.avgdl = sum(len(d) for d in self.docs) / len(self.docs)
        df: dict[str, int] = {}
        for doc in self.docs:
            for term in set(doc):
                df[term] = df.get(term, 0) + 1
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def _lexical(self, query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        terms = [t for t in tokenize(expand_query(query)) if t in self.idf]
        if not terms:
            return np.zeros(len(self.chunks), dtype=np.float32)
        ceiling = sum(self.idf[t] for t in terms) * (k1 + 1)
        scores = np.zeros(len(self.chunks), dtype=np.float32)
        for i, doc in enumerate(self.docs):
            length = len(doc)
            for t in terms:
                tf = doc.count(t)
                if tf:
                    scores[i] += self.idf[t] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / self.avgdl))
        return scores / ceiling

    def search(self, query: str, k: int = 3, lang: str | None = None) -> list[tuple[float, Chunk]]:
        query = to_third_person(query)
        if not hasattr(self, "docs"):
            self._build_lexical()
        cleaned = " ".join(t for t in re.findall(r"\w+", expand_query(query)) if t.lower() not in STOPWORDS) or query
        encoded = self.embedder.encode([cleaned, query])
        dense = self.vectors @ encoded[0]
        question = np.zeros(len(self.chunks), dtype=np.float32)
        if len(self.q_vectors):
            sims = self.q_vectors @ encoded[1]
            np.maximum.at(question, self.q_owner, sims)
        w = WEIGHTS
        scores = w["question"] * question + w["dense"] * dense + w["lexical"] * self._lexical(query)
        if lang:
            scores = np.where(np.array([c.lang == lang for c in self.chunks]), scores, -1.0)
        order = np.argsort(-scores)[:k]
        return [(float(scores[i]), self.chunks[i]) for i in order]


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
