import { useEffect, useState } from "react";

const emptyAnalytics = {
  total: 0,
  in_count: 0,
  out_count: 0,
  by_type: {},
  by_color: {},
  recent: [],
};

export default function App() {
  const [rtspUrl, setRtspUrl] = useState("rtsp://127.0.0.1:8554/cctv");
  const [health, setHealth] = useState(null);
  const [status, setStatus] = useState({ state: "idle", message: "Idle" });
  const [analytics, setAnalytics] = useState(emptyAnalytics);
  const [uploadName, setUploadName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function refresh() {
    const [h, s, a] = await Promise.all([
      fetch("/api/health").then((r) => r.json()),
      fetch("/api/status").then((r) => r.json()),
      fetch("/api/analytics").then((r) => (r.ok ? r.json() : emptyAnalytics)).catch(() => emptyAnalytics),
    ]);
    setHealth(h);
    setStatus(s);
    if (a && typeof a.total === "number") {
      setAnalytics(a);
    }
  }

  useEffect(() => {
    refresh().catch((err) => setError(String(err)));
    const id = setInterval(() => {
      refresh().catch(() => {});
    }, 2000);
    return () => clearInterval(id);
  }, []);

  async function post(url, options) {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(url, options);
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || res.statusText);
      }
      await refresh();
      return data;
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  function startLive() {
    return post("/api/live/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rtsp_url: rtspUrl }),
    });
  }

  async function onUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    const data = await post("/api/video/upload", { method: "POST", body: form });
    if (data?.ok) {
      setUploadName(file.name);
    }
  }

  const originalSrc = "/api/stream/original";
  const processedSrc = "/api/stream/processed";

  return (
    <div className="app">
      <h1>VeloTrack AI</h1>
      <p className="subtitle">
        Real-time vehicle analytics — live RTSP via MediaMTX or uploaded MP4. CPU YOLO on this
        machine; DeepStream configs are separate for NVIDIA hosts.
      </p>

      <div className="grid">
        <div className="card">
          <h2>Live camera</h2>
          <label htmlFor="rtsp">CCTV RTSP URL</label>
          <input
            id="rtsp"
            type="text"
            value={rtspUrl}
            onChange={(e) => setRtspUrl(e.target.value)}
            placeholder="rtsp://camera-ip:554/stream or rtsp://127.0.0.1:8554/cctv"
          />
          <div className="row">
            <button disabled={busy} onClick={startLive}>
              Connect & process
            </button>
            <button className="secondary" disabled={busy} onClick={() => post("/api/live/stop", { method: "POST" })}>
              Stop live
            </button>
          </div>
        </div>

        <div className="card">
          <h2>Test video</h2>
          <label htmlFor="video">Upload MP4</label>
          <input id="video" type="file" accept="video/mp4,video/*" onChange={onUpload} />
          <p className="status">{uploadName ? `Uploaded: ${uploadName}` : "No file uploaded yet"}</p>
          <div className="row">
            <button disabled={busy || !uploadName} onClick={() => post("/api/video/process", { method: "POST" })}>
              Process video
            </button>
            <button className="secondary" disabled={busy} onClick={() => post("/api/process/stop", { method: "POST" })}>
              Stop
            </button>
          </div>
        </div>

        <div className="card">
          <h2>Original</h2>
          <img className="preview" src={originalSrc} alt="Original video frames" />
        </div>
        <div className="card">
          <h2>Processed</h2>
          <img className="preview" src={processedSrc} alt="Processed detections" />
        </div>

        <div className="card">
          <h2>Vehicle counts</h2>
          <div className="metrics">
            <div className="metric">
              <span>Total crossings</span>
              <strong>{analytics.total}</strong>
            </div>
            <div className="metric">
              <span>IN</span>
              <strong>{analytics.in_count}</strong>
            </div>
            <div className="metric">
              <span>OUT</span>
              <strong>{analytics.out_count}</strong>
            </div>
          </div>
          <h2 style={{ marginTop: 16 }}>By type</h2>
          <ul className="list">
            {Object.keys(analytics.by_type).length === 0 && <li>No crossing events yet</li>}
            {Object.entries(analytics.by_type).map(([type, count]) => (
              <li key={type}>
                {type}: {count}
              </li>
            ))}
          </ul>
        </div>

        <div className="card">
          <h2>Color analytics</h2>
          <ul className="list">
            {Object.keys(analytics.by_color).length === 0 && <li>No crossing events yet</li>}
            {Object.entries(analytics.by_color).map(([color, count]) => (
              <li key={color}>
                {color}: {count}
              </li>
            ))}
          </ul>
          <h2 style={{ marginTop: 16 }}>Processing status</h2>
          <p className={`status ${status.state === "error" ? "error" : "ok"}`}>
            {status.state} — {status.message}
            {status.mode ? ` (${status.mode})` : ""}
            {status.frames_processed ? ` · frames ${status.frames_processed}` : ""}
          </p>
          <p className="status">
            PostgreSQL: {health?.postgres ? "connected" : health?.postgres_error || "not connected"}
          </p>
          <p className="status">MediaMTX: {health?.mediamtx ? "online" : health?.mediamtx_error || "offline"}</p>
          <p className="status">Inference: {health?.inference || "cpu_yolo"} (DeepStream: {String(health?.deepstream)})</p>
          {error && <p className="status error">{error}</p>}
        </div>

        <div className="card wide">
          <h2>Recent detection records</h2>
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Track</th>
                <th>Type</th>
                <th>Color</th>
                <th>Direction</th>
                <th>Source</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {analytics.recent.length === 0 && (
                <tr>
                  <td colSpan="7">No rows in PostgreSQL yet</td>
                </tr>
              )}
              {analytics.recent.map((row) => (
                <tr key={row.id}>
                  <td>{row.id}</td>
                  <td>{row.vehicle_id}</td>
                  <td>{row.vehicle_type}</td>
                  <td>{row.color}</td>
                  <td>{row.direction}</td>
                  <td>{row.source_type}</td>
                  <td>{row.timestamp}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
