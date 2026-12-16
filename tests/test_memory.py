from chat.memory import InMemorySessionStore


def test_two_turns_in_same_session():
    store = InMemorySessionStore(ttl_seconds=300, max_turns=5)
    store.append_turn("s1", "Apa syarat SKPI?", "Minimal 60 poin TAK.")
    store.append_turn("s1", "Kalau angkatan 22 gimana?", "Berlaku aturan SK TAK 2025.")

    history = store.get_history("s1")
    assert [m["role"] for m in history] == ["user", "assistant", "user", "assistant"]
    assert history[0]["content"] == "Apa syarat SKPI?"
    assert history[3]["content"] == "Berlaku aturan SK TAK 2025."


def test_different_sessions_are_isolated():
    store = InMemorySessionStore(ttl_seconds=300, max_turns=5)
    store.append_turn("s1", "Tanya S1", "Jawab S1")
    store.append_turn("s2", "Tanya S2", "Jawab S2")

    assert [m["content"] for m in store.get_history("s1")] == ["Tanya S1", "Jawab S1"]
    assert [m["content"] for m in store.get_history("s2")] == ["Tanya S2", "Jawab S2"]


def test_session_expires_after_ttl():
    now = [100.0]
    store = InMemorySessionStore(ttl_seconds=60, max_turns=5, clock=lambda: now[0])
    store.append_turn("s1", "Halo", "Hai")

    now[0] = 159.0
    assert len(store.get_history("s1")) == 2

    now[0] = 161.0
    assert store.get_history("s1") == []


def test_session_trims_to_max_turns():
    store = InMemorySessionStore(ttl_seconds=300, max_turns=2)
    store.append_turn("s1", "Q1", "A1")
    store.append_turn("s1", "Q2", "A2")
    store.append_turn("s1", "Q3", "A3")

    history = store.get_history("s1")
    assert [m["content"] for m in history] == ["Q2", "A2", "Q3", "A3"]
