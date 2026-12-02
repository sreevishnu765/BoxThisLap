from datetime import datetime, timedelta, timezone
import fastf1
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="BTL")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/api/sessions/upcoming")
def get_upcoming_sessions(days: int = 7):
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(hours = 3)
    window_end = now + timedelta(days = days)

    schedule = fastf1.get_event_schedule(now.year, include_testing = False)

    sessions = []
    for _, event in schedule.iterrows():
        for i in range(1, 6):
            name = event[f"Session{i}"]
            start = event[f"Session{i}DateUtc"]
            if pd.isna(start) or not name:
                continue
            start = start.to_pydatetime().replace(tzinfo = timezone.utc)
            if window_start<= start <= window_end:
                sessions.append({
                    "event": event["EventName"],
                    "location": event["Location"],
                    "session": name,
                    "start_utc": start.isoformat(),
                })

    return sorted(sessions, key=lambda s: s["start_utc"])