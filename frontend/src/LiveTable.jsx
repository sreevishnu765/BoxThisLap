import { useState } from "react";
import { useLive } from "./useLive";
import "./LiveTable.css";

const cls = (pb, ob) => (ob ? "ob" : pb ? "pb" : "");

const TYRE = {
  SOFT: { letter: "S", color: "#ff3b3b" },
  MEDIUM: { letter: "M", color: "#ffd400" },
  HARD: { letter: "H", color: "#f2f2f2" },
  INTERMEDIATE: { letter: "I", color: "#1fd36b" },
  WET: { letter: "W", color: "#3b9dff" },
};

const FLAG_COLOUR = {
  GREEN: "#1fd36b",
  CLEAR: "#1fd36b",
  YELLOW: "#ffd400",
  "DOUBLE YELLOW": "#ff9f1a",
  RED: "#ff2e2e",
  BLUE: "#3b9dff",
  CHEQUERED: "#ffffff",
  "BLACK AND WHITE": "#9aa3b5",
};

const TRACK = {
  "1": { label: "GREEN FLAG", tone: "green" },
  "2": { label: "YELLOW FLAG", tone: "yellow" },
  "4": { label: "SAFETY CAR", tone: "yellow" },
  "5": { label: "RED FLAG", tone: "red" },
  "6": { label: "VIRTUAL SAFETY CAR", tone: "yellow" },
  "7": { label: "VSC ENDING", tone: "yellow" },
};

const SESSION_STATUS = {
  Inactive: "Not started",
  Started: "Live",
  Aborted: "Aborted",
  Finished: "Finished",
  Finalised: "Finalised",
  Ends: "Ended",
};

function Tyre({ tyre }) {
  if (!tyre || !tyre.compound) return null;
  const t = TYRE[tyre.compound];
  if (!t) return <span>?</span>;
  return (
    <span className="tyre">
      <span className="tyre-dot" style={{ "--c": t.color }}>
        {t.letter}
      </span>
      <span className="num">
        {tyre.age ?? ""}
        {tyre.new ? "" : "*"}
      </span>
    </span>
  );
}

function FlagPill({ data }) {
  if (data.chequered && data.track_status?.code !== "5") {
    return <span className="pill chequered">🏁 CHEQUERED FLAG</span>;
  }
  const ts = data.track_status || {};
  const f = TRACK[ts.code];
  if (!f) return <span className="pill neutral">{ts.message || "—"}</span>;
  return <span className={`pill ${f.tone}`}>{f.label}</span>;
}

function SessionBar({ data }) {
  const w = data.weather || {};
  const lap = data.lap || {};
  const s = data.session || {};
  const st = data.status?.Status;
  return (
    <div className="bar">
      <div>
        <div className="title">{s.Meeting?.Name || "Live timing"}</div>
        <div className="sub">
          {s.Name}
          {st ? ` · ${SESSION_STATUS[st] || st}` : ""}
        </div>
      </div>
      <FlagPill data={data} />
      {lap.current != null && (
        <span className="stat">
          Lap{" "}
          <b>
            {lap.current}
            {lap.total ? ` / ${lap.total}` : ""}
          </b>
        </span>
      )}
      <span className="stat">
        Air <b>{w.air ?? "–"}°C</b>
      </span>
      <span className="stat">
        Track <b>{w.track ?? "–"}°C</b>
      </span>
      <span className="stat">
        Humidity <b>{w.humidity ?? "–"}%</b>
      </span>
      <span className="stat">
        Wind <b>{w.wind ?? "–"} m/s</b>
      </span>
      <span className="stat">
        <b>{w.rain ? "Rain" : "Dry"}</b>
      </span>
    </div>
  );
}

function RaceControl({ messages }) {
  const [hideBlue, setHideBlue] = useState(true);
  const shown = (messages || []).filter((m) => !(hideBlue && m.Flag === "BLUE"));
  return (
    <div className="rc">
      <div className="rc-head">
        <h3>Race control</h3>
        <label>
          <input
            type="checkbox"
            checked={hideBlue}
            onChange={(e) => setHideBlue(e.target.checked)}
          />{" "}
          Hide blue flags
        </label>
      </div>
      <ul>
        {shown.map((m, i) => (
          <li key={i}>
            <span
              className="dot"
              style={{ background: FLAG_COLOUR[m.Flag] || "#5b6478" }}
            />
            <span className="when">
              {m.Utc ? new Date(m.Utc + "Z").toLocaleTimeString() : ""}
              {m.Lap ? ` · L${m.Lap}` : ""}
            </span>
            <span>{m.Message}</span>
          </li>
        ))}
        {shown.length === 0 && <li className="when">No messages yet.</li>}
      </ul>
    </div>
  );
}

export default function LiveTable() {
  const { data, error } = useLive();
  if (error) return <div className="live"><p>Can't reach the backend.</p></div>;
  if (!data) return <div className="live"><p>Loading…</p></div>;

  return (
    <div className="live">
      <SessionBar data={data} />
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th className="l">Pos</th>
              <th className="l">Driver</th>
              <th>Gap</th>
              <th>Int</th>
              <th>Last</th>
              <th>Best</th>
              <th>S1</th>
              <th>S2</th>
              <th>S3</th>
              <th className="l">Tyre</th>
              <th>Pits</th>
            </tr>
          </thead>
          <tbody>
            {data.drivers.map((d) => (
              <tr key={d.number} className={d.active ? "" : "idle"}>
                <td className="pos">
                  {d.position}
                  {d.finished && <span className="chq">🏁</span>}
                </td>
                <td
                  className="drv"
                  style={{
                    "--team": d.team_colour ? `#${d.team_colour}` : "#5b6478",
                  }}
                >
                  <span className={`tla${d.fastest ? " fastest" : ""}`}>
                    {d.tla}
                  </span>
                  <span className="team">{d.team}</span>
                  {d.in_pit && <span className="pit">PIT</span>}
                </td>
                <td className="num">{d.gap}</td>
                <td className="num">{d.interval}</td>
                <td className={`num ${cls(d.last_pb, d.last_ob)}`}>
                  {d.last_lap}
                </td>
                <td className={`num${d.fastest ? " ob" : ""}`}>{d.best_lap}</td>
                {d.sectors.map((s, i) => (
                  <td key={i} className={`num ${cls(s.pb, s.ob)}`}>
                    {s.value}
                  </td>
                ))}
                <td>
                  <Tyre tyre={d.tyre} />
                </td>
                <td className="num">{d.pits}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <RaceControl messages={data.race_control} />
    </div>
  );
}