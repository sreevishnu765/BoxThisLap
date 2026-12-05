import json
import sys
from app.live.state import LiveState

def replay(path: str = "raw.jsonl") -> LiveState:
    live = LiveState()
    with open(path, encoding="utf-8") as f:
        for line in f:
            msg = json.loads(json.loads(line)["m"])
            if msg.get("type") == 3:
                live.apply_snapshot((msg["result"]))
            elif msg.get("type") == 1 and msg.get("target") == "feed":
                topic, patch, _ts = msg["arguments"]
                live.apply_delta(topic, patch)

    return live


if __name__ == "__main__":
    live = replay(sys.argv[1] if len(sys.argv) > 1 else "raw.jsonl")
    drivers = live.state["DriverList"]
    timing = live.state["TimingData"]["Lines"]
    for num, d in drivers.items():
        if num == "_kf":
            continue
        t = timing.get(num, {})
        pos = t.get("Position", "-")
        last = t.get("LastLapTime", {}).get("Value", "-")
        best = t.get("BestLapTime", {}).get("Value", "-")
        note = "" if num in live.touched else "  (no updates)"
        print(d.get("Tla", num), pos, last, best, note)