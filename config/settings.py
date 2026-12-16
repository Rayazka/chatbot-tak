import os
from pathlib import Path

EMBED_MODEL = "nomic-embed-text-v1.5"
LLM_MODEL = "openai/gpt-oss-20b"
MIN_SCORE = 0.30
TOP_K = 5
TEMPERATURE = 0.1
MAX_RETRIES = 3
SESSION_TTL_SECONDS = 1800
MAX_HISTORY_TURNS = 10
SOURCE_MD = Path("SK_TAK_2025.md")
SOURCE_CSV = Path("TemplateAI.csv")
STORE_PATH = Path("data/store.json")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
