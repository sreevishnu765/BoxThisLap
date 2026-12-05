import asyncio
import json
import httpx
import time
import websockets
from urllib.parse import quote
import logging
from datetime import datetime, timezone
from app.live.state import LiveState

BASE = "https://livetiming.formula1.com/signalrcore"
HEADERS = {"User-Agent": "BestHTTP", "Accept-Encoding": "gzip, identity"}


async def negotiate() -> tuple[str, str]:
    async with httpx.AsyncClient(headers=HEADERS) as client:
        params = {"negotiateVersion": "1"}
        await client.options(f"{BASE}/negotiate", params=params)
        resp = await client.post(f"{BASE}/negotiate", params=params)
        resp.raise_for_status()
        token = resp.json()["connectionToken"]
        cookie = "; ".join(f"{k}={v}" for k, v in client.cookies.items())
    return token, cookie

RS = "\x1e"
TOPICS = [
    "Heartbeat", "SessionInfo", "SessionStatus", "DriverList", "TimingData",
    "TimingAppData", "TyreStintSeries", "LapCount", "WeatherData", "TrackStatus",
    "RaceControlMessages", "ExtrapolatedClock", "SessionData",
]

def new_raw_path() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"raw_{stamp}.jsonl"

def handle(live: LiveState, part: str) -> None:
    msg = json.loads(part)
    if msg.get("type") == 3:
        live.apply_snapshot(msg["result"])
    elif msg.get("type") == 1 and msg.get("target") == "feed":
        topic, patch, _ts = msg["arguments"]
        live.apply_delta(topic, patch)

async def run_once(live: LiveState) -> None:
    token, cookie = await negotiate()
    url = f"wss://livetiming.formula1.com/signalrcore?id={quote(token, safe='')}"
    headers = {"User-Agent": "BestHTTP", "Cookie": cookie}

    async with websockets.connect(url, additional_headers=headers) as ws:
        await ws.send(json.dumps({"protocol": "json", "version": 1}) + RS)
        await ws.send(json.dumps({
            "type": 1,
            "invocationId": "1",
            "target": "Subscribe",
            "arguments": [TOPICS],
        }) + RS)

        live.reset()
        path = new_raw_path()
        logging.info("connected, recording to %s", path)
        with open(path, "a", encoding="utf-8") as f:
            async for raw in ws:
                for part in raw.split(RS):
                    if part:
                        f.write(json.dumps({"t": time.time(), "m": part}) + "\n")
                        f.flush()
                        try:
                            handle(live, part)
                        except Exception:
                            logging.exception("failed to apply message")

async def stream(live: LiveState | None = None) -> None:
    live = live or LiveState()
    delay = 2
    while True:
        started = time.monotonic()
        try:
            await run_once(live)
        except (websockets.ConnectionClosed, httpx.HTTPError, OSError, asyncio.TimeoutError) as e:
            logging.warning("dropped: %r", e)
        if time.monotonic() - started > 60:
            delay = 2
        logging.info("retrying in %ss", delay)
        await asyncio.sleep(delay)
        delay = min(delay * 2, 30)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(stream())

