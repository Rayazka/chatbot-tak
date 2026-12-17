import argparse
import asyncio
import json
import statistics
import time

import httpx


async def _one_request(client, url, message, index):
    started = time.perf_counter()
    first_token_at = None
    tokens = 0
    error = None
    try:
        async with client.stream(
            "POST",
            url,
            json={"session_id": f"load-{index}", "message": message},
        ) as response:
            if response.status_code != 200:
                await response.aread()
                error = f"HTTP {response.status_code}"
            else:
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = json.loads(line[5:].strip())
                    if "token" in payload and payload["token"]:
                        if first_token_at is None:
                            first_token_at = time.perf_counter()
                        tokens += 1
    except Exception as exc:  # pragma: no cover - network dependent
        error = type(exc).__name__
    ended = time.perf_counter()
    return {
        "ttft": (first_token_at - started) if first_token_at else None,
        "duration": ended - started,
        "tokens": tokens,
        "error": error,
    }


async def run_load(url, concurrency, requests, message, timeout):
    limits = httpx.Limits(max_connections=concurrency, max_keepalive_connections=concurrency)
    async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
        semaphore = asyncio.Semaphore(concurrency)

        async def worker(i):
            async with semaphore:
                return await _one_request(client, url, message, i)

        return await asyncio.gather(*(worker(i) for i in range(requests)))


def summarize(results):
    ok = [r for r in results if not r["error"]]
    ttft = [r["ttft"] for r in ok if r["ttft"] is not None]
    generation_speeds = [
        r["tokens"] / max(r["duration"] - r["ttft"], 0.001)
        for r in ok
        if r["ttft"] is not None and r["tokens"] > 0
    ]
    return {
        "requests": len(results),
        "success": len(ok),
        "errors": len(results) - len(ok),
        "error_types": sorted({r["error"] for r in results if r["error"]}),
        "ttft_avg_seconds": round(statistics.mean(ttft), 3) if ttft else None,
        "ttft_p95_seconds": (
            round(sorted(ttft)[max(int(len(ttft) * 0.95) - 1, 0)], 3) if ttft else None
        ),
        "token_speed_avg": round(statistics.mean(generation_speeds), 2) if generation_speeds else None,
    }


def main():
    parser = argparse.ArgumentParser(description="Uji beban endpoint /api/chat")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/chat")
    parser.add_argument("--concurrency", type=int, default=50)
    parser.add_argument("--requests", type=int, default=50)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--message", default="Berapa nilai minimal TAK untuk jenjang Sarjana?")
    args = parser.parse_args()
    results = asyncio.run(
        run_load(args.url, args.concurrency, args.requests, args.message, args.timeout)
    )
    print(json.dumps(summarize(results), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
