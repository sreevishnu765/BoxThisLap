def merge(state: dict, patch: dict) -> None:
    for key, val in patch.items():
        cur = state.get(key)
        if isinstance(cur, dict) and isinstance(val, dict):
            merge(cur, val)
        elif isinstance(cur, list) and isinstance(val, dict):
            for idx, item in val.items():
                i = int(idx)
                while len(cur) <= i:
                    cur.append({})
                if isinstance(cur[i], dict) and isinstance(item, dict):
                    merge(cur[i], item)
                else:
                    cur[i] = item
        else:
            state[key] = val

def _sectors(t: dict) -> list[dict]:
    secs = t.get("Sectors", [])
    if not isinstance(secs, list):
        secs = []
    out = []
    for i in range(3):
        s = secs[i] if i < len(secs) and isinstance(secs[i], dict) else {}
        out.append({
            "value": s.get("Value") or None,
            "pb": bool(s.get("PersonalFastest")),
            "ob": bool(s.get("OverallFastest")),
        })
    return out

def _tyre(app_line: dict):
    stints = app_line.get("Stints")
    if isinstance(stints, dict):
        stints = [stints[k] for k in sorted(stints, key=lambda k: int(k) if str(k).isdigit() else 999)
                  if isinstance(stints[k], dict)]
    if not isinstance(stints, list) or not stints:
        return None
    cur = stints[-1]
    if not isinstance(cur, dict):
        return None
    return {
        "compound": cur.get("Compound"),
        "age": cur.get("TotalLaps"),
        "new": str(cur.get("New")).lower() == "true",
        "stints": len(stints),
    }

def _as_list(x) -> list:
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        keys = [k for k in x if str(k).isdigit()]
        keys.sort(key=int)
        return [x[k] for k in keys]
    return []

def _lap_secs(s):
    if not s or not isinstance(s, str):
        return None
    try:
        if ":" in s:
            m, sec = s.split(":")
            return int(m) * 60 + float(sec)
        return float(s)
    except ValueError:
        return None
    
class LiveState:
    def __init__(self) -> None:
        self.state: dict = {}
        self.touched: set[str] = set()
        self.chequered: bool = False
        self.laps_at_flag: dict[str, int] = {}
        self.finished: set[str] = set()

    def _lines(self) -> dict:
        td = self.state.get("TimingData")
        lines = td.get("Lines") if isinstance(td, dict) else None
        return lines if isinstance(lines, dict) else {}

    def _laps(self, num: str) -> int:
        t = self._lines().get(num)
        n = t.get("NumberOfLaps") if isinstance(t, dict) else None
        return n if isinstance(n, int) else 0

    def _retired(self, num: str) -> bool:
        t = self._lines().get(num)
        return bool(isinstance(t, dict) and t.get("Retired"))

    def _flag_shown(self) -> bool:
        # Only the latest track-wide flag counts: chequered stays on until
        # a green or red flag comes after it (e.g. start of Q2 / Q3).
        rc = self.state.get("RaceControlMessages")
        msgs = _as_list(rc.get("Messages")) if isinstance(rc, dict) else []
        for m in reversed(msgs):
            if (
                isinstance(m, dict)
                and m.get("Scope") == "Track"
                and m.get("Flag") in ("CHEQUERED", "GREEN", "RED")
            ):
                return m.get("Flag") == "CHEQUERED"
        return False

    def apply_snapshot(self, result: dict) -> None:
        self.state = result
        self.finished = set()
        self.laps_at_flag = {}
        self.chequered = self._flag_shown()
        if self.chequered:
            for num in self._lines():
                if num != "_kf" and self._laps(num) > 0 and not self._retired(num):
                    self.finished.add(num)

    def apply_delta(self, topic: str, patch) -> None:
        if not isinstance(patch, dict):
            self.state[topic] = patch
            return
        if topic == "TimingData":
            lines = patch.get("Lines")
            if isinstance(lines, dict):
                self.touched.update(lines)
        merge(self.state.setdefault(topic, {}), patch)

        if topic == "RaceControlMessages":
            shown = self._flag_shown()
            if shown and not self.chequered:
                self.chequered = True
                self.laps_at_flag = {
                    n: self._laps(n) for n in self._lines() if n != "_kf"
                }
            elif not shown and self.chequered:
                self.chequered = False
                self.laps_at_flag = {}
                self.finished = set()
        elif topic == "TimingData" and self.chequered:
            lines = patch.get("Lines")
            if isinstance(lines, dict):
                for num in lines:
                    if (
                        self._laps(num) > self.laps_at_flag.get(num, 0)
                        and not self._retired(num)
                    ):
                        self.finished.add(num)

    def reset(self) -> None:
        self.state = {}
        self.touched = set()
        self.chequered = False
        self.laps_at_flag = {}
        self.finished = set()

    def timing_table(self) -> list[dict]:
        drivers = self.state.get("DriverList", {})
        lines = self._lines()
        apps = self.state.get("TimingAppData", {}).get("Lines", {})
        rows = []
        for num, d in drivers.items():
            if num == "_kf":
                continue
            t = lines.get(num, {})
            rows.append({
                "number": num,
                "tla": d.get("Tla"),
                "name": d.get("FullName"),
                "team": d.get("TeamName"),
                "team_colour": d.get("TeamColour"),
                "position": t.get("Position"),
                "last_lap": t.get("LastLapTime", {}).get("Value"),
                "best_lap": t.get("BestLapTime", {}).get("Value"),
                "gap": t.get("GapToLeader") or t.get("TimeDiffToFastest"),
                "interval": (t.get("IntervalToPositionAhead") or {}).get("Value")
                            or t.get("TimeDiffToPositionAhead"),
                "sectors": _sectors(t),
                "laps": t.get("NumberOfLaps"),
                "pits": t.get("NumberOfPitStops"),
                "in_pit": bool(t.get("InPit")),
                "tyre": _tyre(apps.get(num, {})),
                "last_pb": bool(t.get("LastLapTime", {}).get("PersonalFastest")),
                "last_ob": bool(t.get("LastLapTime", {}).get("OverallFastest")),
                "finished": num in self.finished,
                "active": num in self.touched,
            })
        secs = {r["number"]: _lap_secs(r["best_lap"]) for r in rows}
        secs = {n: s for n, s in secs.items() if s}
        fastest = min(secs, key=secs.get) if secs else None
        for r in rows:
            r["fastest"] = r["number"] == fastest
        rows.sort(key=lambda r: int(r["position"]) if r["position"] else 99)
        return rows

    def extras(self) -> dict:
        w = self.state.get("WeatherData")
        w = w if isinstance(w, dict) else {}
        ts = self.state.get("TrackStatus")
        ts = ts if isinstance(ts, dict) else {}
        rc = self.state.get("RaceControlMessages")
        rc = rc if isinstance(rc, dict) else {}
        msgs = [m for m in _as_list(rc.get("Messages")) if isinstance(m, dict)]
        lc = self.state.get("LapCount")
        lc = lc if isinstance(lc, dict) else {}
        return {
            "weather": {
                "air": w.get("AirTemp"),
                "track": w.get("TrackTemp"),
                "humidity": w.get("Humidity"),
                "wind": w.get("WindSpeed"),
                "rain": w.get("Rainfall") not in (None, "", "0"),
            },
            "track_status": {"code": ts.get("Status"), "message": ts.get("Message")},
            "lap": {"current": lc.get("CurrentLap"), "total": lc.get("TotalLaps")},
            "chequered": self.chequered,
            "race_control": list(reversed(msgs[-40:])),
        }