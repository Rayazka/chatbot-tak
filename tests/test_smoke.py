from config.settings import EMBED_MODEL, LLM_MODEL, MIN_SCORE, STORE_PATH


def test_settings_constants():
    assert EMBED_MODEL == "nomic-embed-text-v1.5"
    assert LLM_MODEL == "openai/gpt-oss-20b"
    assert MIN_SCORE == 0.30
    assert STORE_PATH.as_posix() == "data/store.json"
