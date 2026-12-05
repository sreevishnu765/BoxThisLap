import fastf1
import pandas as pd

schedule = fastf1.get_event_schedule(2026)

now = pd.Timestamp.now("UTC").tz_localize(None)
week_later = now + pd.Timedelta(days = 7)

upcoming = []
for _, event in schedule.iterrows():
    for n in range(1,6):
        start = event[f"Session{n}DateUtc"]
        if pd.notna(start) and now <= start <= week_later:
            upcoming.append((start, event["EventName"], event[f"Session{n}"]))

upcoming.sort()
for start, event_name, session in upcoming:
    ist = start.tz_localize("UTC").tz_convert("Asia/Kolkata")
    print(ist, event_name, session)