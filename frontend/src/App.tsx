import { useEffect, useState } from "react";

type Session = {
  event: string;
  location: string;
  session: string;
  start_utc: string;
};

export default function App() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("http://localhost:8000/api/sessions/upcoming")
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(setSessions)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p>Could not load sessions: {error}</p>;

  return (
    <main>
      <h1>BTL</h1>
      <h2>Upcoming sessions</h2>
      <ul>
        {sessions.map((s) => (
          <li key={s.start_utc}>
            {s.event} · {s.session} ·{" "}
            {new Date(s.start_utc).toLocaleString()}
          </li>
        ))}
      </ul>
    </main>
  );
}