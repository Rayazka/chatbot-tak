import os

from groq import Groq

from config.settings import MAX_RETRIES


def make_client(api_key=None):
    key = api_key or os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError(
            "GROQ_API_KEY belum diset. Isi environment variable GROQ_API_KEY "
            "dengan kunci dari https://console.groq.com sebelum menjalankan program."
        )
    return Groq(api_key=key, max_retries=MAX_RETRIES)
