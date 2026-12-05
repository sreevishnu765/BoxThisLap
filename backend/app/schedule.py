import fastf1
import pandas as pd

DURATION_MIN = {
    "Practice 1": 60,
    "Practice 2": 60,
    "Practice 3": 60,
    "Sprint Qualifying": 45,
    "Sprint Shootout": 45,
    "Sprint": 40,
    "Qualifying": 60,
    "Race": 120,
}
DEFAULT_MIN = 60


def get_upcoming_sessions(days=7):
    schedule = fastf1.get_event_schedule(2026)
    now = pd.Timestamp.now("UTC").tz_localize(None)
    window_end = now + pd.Timedelta(days=days)

    sessions = []
    for _, event in schedule.iterrows():
        for n in range(1, 6):
            start = event[f"Session{n}DateUtc"]
            if pd.isna(start):
                continue

            name = event[f"Session{n}"]
            end = start + pd.Timedelta(minutes=DURATION_MIN.get(name, DEFAULT_MIN))

            if end >= now and start <= window_end:
                sessions.append({
                    "event": event["EventName"],
                    "session": name,
                    "start_utc": start.isoformat() + "Z",
                    "end_utc": end.isoformat() + "Z",
                })

    sessions.sort(key=lambda s: s["start_utc"])
    return sessions