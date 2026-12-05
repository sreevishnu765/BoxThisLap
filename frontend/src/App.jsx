import { useEffect, useState } from "react";
import LiveTable from "./LiveTable";
import "./App.css";

const API = import.meta.env.VITE_API_URL ?? "";

function isLive(s, now) {
  const start = new Date(s.start_utc).getTime();
  const end = new Date(s.end_utc).getTime();
  return now >= start && now < end;
}

export default function App() {
  const [sessions, setSessions] = useState([]);
  const [selected, setSelected] = useState(null);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    fetch(`${API}/api/sessions/upcoming`)
      .then((res) => res.json())
      .then((data) => setSessions(Array.isArray(data) ? data : []))
      .catch(() => setSessions([]));
  }, []);

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 15000);
    return () => clearInterval(id);
  }, []);

  // Session page
  if (selected) {
    const notStarted = new Date(selected.start_utc).getTime() > now;
    const live = isLive(selected, now);

    return (
      <div className="app">
        <button
          className="back"
          onClick={() => setSelected(null)}
          aria-label="Back"
        >
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M19 12H5M12 19l-7-7 7-7" />
          </svg>
        </button>

        <div className="page-head">
          <h1 className="page-title">{selected.session}</h1>
          {live && <span className="live-badge">LIVE</span>}
        </div>
        <p className="page-sub">{selected.event}</p>

        {notStarted ? (
          <p className="notice">Session not started yet.</p>
        ) : (
          <LiveTable />
        )}
      </div>
    );
  }

  // Home page
  return (
    <div className="home">
      <h1 className="brand">BoxThisLap</h1>

      <div className="home-bottom">
        <h2 className="section-title">Upcoming sessions</h2>
        <div className="sessions">
          {sessions.map((s, i) => (
            <button
              key={i}
              className="session"
              onClick={() => setSelected(s)}
            >
              {isLive(s, now) && <span className="live-badge">LIVE</span>}
              <span className="session-name">{s.session}</span>
              <span className="session-meta">{s.event}</span>
              <span className="session-meta">
                {new Date(s.start_utc).toLocaleString([], {
                  weekday: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}