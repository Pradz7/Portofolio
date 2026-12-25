import re
import time
from collections import defaultdict, deque

MAX_QUESTION_CHARS = 300

_INDONESIAN_HINTS = re.compile(
    r"\b(apa|siapa|bagaimana|kenapa|mengapa|dimana|di mana|kapan|bisa|apakah|yang|dan|dengan|untuk|kamu|anda|pernah|sedang|sekarang|kuliah|kerja|pengalaman|proyek|tentang|ceritakan|bersedia|berapa|gaji|tinggal|lulus|jurusan|kampus|magang|punya|bahasa|mau|ingin|saya|aku|pindah|kota|sertifikat|lomba|hobi|dirimu|perkenalkan|rencana|kelebihan|kelemahan|bekerja|belajar|dikuasai|menguasai|teknologi|minat|tahun|lama)\b",
    re.IGNORECASE,
)

MESSAGES = {
    "en": {
        "off_topic": "I can only answer questions about Pradnya's background, skills, projects, and experience. Try asking about Pradnya's tech stack, projects, or how to contact Pradnya.",
        "too_long": "That question is too long. Please keep it under 300 characters.",
        "empty": "Please type a question.",
        "rate_limited": "Too many questions in a short time. Please wait a moment and try again.",
    },
    "id": {
        "off_topic": "Saya hanya bisa menjawab pertanyaan tentang latar belakang, skill, proyek, dan pengalaman Pradnya. Coba tanyakan tentang stack teknologinya, proyeknya, atau cara menghubunginya.",
        "too_long": "Pertanyaannya terlalu panjang. Mohon tulis kurang dari 300 karakter.",
        "empty": "Silakan ketik pertanyaan.",
        "rate_limited": "Terlalu banyak pertanyaan dalam waktu singkat. Tunggu sebentar lalu coba lagi.",
    },
}


def detect_language(text: str) -> str:
    return "id" if len(_INDONESIAN_HINTS.findall(text)) >= 1 else "en"


def clean_question(raw: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", raw or "")
    return re.sub(r"\s+", " ", text).strip()


class RateLimiter:
    def __init__(self, max_requests: int = 8, window_seconds: float = 60.0, clock=time.monotonic):
        self.max_requests = max_requests
        self.window = window_seconds
        self.clock = clock
        self.hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self.clock()
        hits = self.hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.max_requests:
            return False
        hits.append(now)
        return True
