import argparse
import math
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import httpx


DEFAULT_BASE_URL = "http://localhost:8080"
DEFAULT_EMAIL = "user.seed@example.com"
DEFAULT_PASSWORD = "user123"


def parse_args():
    parser = argparse.ArgumentParser(description="Simple load test for /rooms/{roomId}/slots/list")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--room-id")
    parser.add_argument("--date")
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=10.0)
    return parser.parse_args()


def percentile(values: list[float], percent: int) -> float:
    if not values:
        return 0.0

    sorted_values = sorted(values)
    index = math.ceil(len(sorted_values) * percent / 100) - 1
    return sorted_values[max(index, 0)]


def login(base_url: str, email: str, password: str, timeout: float) -> str:
    response = httpx.post(
        f"{base_url}/login",
        json={"email": email, "password": password},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()["token"]


def choose_room_id(base_url: str, headers: dict, timeout: float) -> str:
    response = httpx.get(f"{base_url}/rooms/list", headers=headers, timeout=timeout)
    response.raise_for_status()
    rooms = response.json()["rooms"]
    if not rooms:
        raise RuntimeError("No rooms found. Create rooms first or run seed.")
    return rooms[0]["id"]


def request_slots(base_url: str, room_id: str, target_date: str, headers: dict, timeout: float) -> dict:
    started_at = time.perf_counter()
    try:
        response = httpx.get(
            f"{base_url}/rooms/{room_id}/slots/list",
            params={"date": target_date},
            headers=headers,
            timeout=timeout,
        )
        elapsed_ms = (time.perf_counter() - started_at) * 1000
        return {
            "ok": response.status_code == 200,
            "status_code": response.status_code,
            "elapsed_ms": elapsed_ms,
            "slots_count": len(response.json().get("slots", [])) if response.status_code == 200 else 0,
        }
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started_at) * 1000
        return {
            "ok": False,
            "status_code": None,
            "elapsed_ms": elapsed_ms,
            "error": str(exc),
            "slots_count": 0,
        }


def main():
    args = parse_args()
    base_url = args.base_url.rstrip("/")
    target_date = args.date or (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()

    token = login(base_url, args.email, args.password, args.timeout)
    headers = {"Authorization": f"Bearer {token}"}

    room_id = args.room_id or choose_room_id(base_url, headers, args.timeout)

    warmup = request_slots(base_url, room_id, target_date, headers, args.timeout)
    if not warmup["ok"]:
        print("Warmup request failed.")
        print(warmup)
        raise SystemExit(1)

    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [
            executor.submit(request_slots, base_url, room_id, target_date, headers, args.timeout)
            for _ in range(args.requests)
        ]
        results = [future.result() for future in futures]

    durations = [result["elapsed_ms"] for result in results]
    successful_results = [result for result in results if result["ok"]]
    failed_results = [result for result in results if not result["ok"]]

    print("Load test finished.")
    print(f"Room id: {room_id}")
    print(f"Date: {target_date}")
    print(f"Requests: {args.requests}")
    print(f"Concurrency: {args.concurrency}")
    print(f"Successful responses: {len(successful_results)}")
    print(f"Failed responses: {len(failed_results)}")
    print(f"Average time: {statistics.mean(durations):.2f} ms")
    print(f"P95 time: {percentile(durations, 95):.2f} ms")
    print(f"Warmup slots count: {warmup['slots_count']}")

    if failed_results:
        print("Example failure:")
        print(failed_results[0])


if __name__ == "__main__":
    main()
