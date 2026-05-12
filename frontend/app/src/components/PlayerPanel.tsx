import { useEffect, useRef, useState } from "react";
import WaveSurfer from "wavesurfer.js";

type Song = {
  id: number;
  title: string;
  artist?: string | null;
  file_path: string;
};

type Props = {
  fileUrl: string | null;
  selected: Song | null;
  busy: string;
  onAnalyze: () => void;
  onSeparateMode: (mode: string) => void;
  stopSignal: number;
};

export function PlayerPanel({
  fileUrl,
  selected,
  busy,
  onAnalyze,
  onSeparateMode,
  stopSignal,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wavesurferRef = useRef<WaveSurfer | null>(null);

  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [selectedMode, setSelectedMode] = useState("");

  function formatTime(sec: number) {
    if (!sec || isNaN(sec)) return "00:00";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  useEffect(() => {
    if (!containerRef.current) return;

    const ws = WaveSurfer.create({
      container: containerRef.current,
      waveColor: "#555",
      progressColor: "#f5a623",
      cursorColor: "#f5a623",
      height: 200,
      barWidth: 2,
    });

    wavesurferRef.current = ws;

    ws.on("audioprocess", () => {
      setCurrentTime(ws.getCurrentTime());
    });

    ws.on("seeking", () => {
      setCurrentTime(ws.getCurrentTime());
    });

    ws.on("ready", () => {
      setDuration(ws.getDuration());
      setCurrentTime(0);
    });

    return () => {
      ws.destroy();
      wavesurferRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!fileUrl || !wavesurferRef.current) return;

    setCurrentTime(0);
    setDuration(0);
    wavesurferRef.current.load(fileUrl);
  }, [fileUrl]);

  useEffect(() => {
    wavesurferRef.current?.pause();
  }, [stopSignal]);

  function handleStartSeparation() {
    if (!selectedMode) return;
    onSeparateMode(selectedMode);
  }

  return (
    <div>
      <div className="topbar">
        <div>
          <h1>{selected ? selected.title : "No song selected"}</h1>
          <p>{selected?.artist || "Unknown Artist"}</p>
        </div>

        <div className="status">{busy || "Ready"}</div>
      </div>

      <div className="waveform-shell" ref={containerRef}></div>

      <div style={{ margin: "10px 0", color: "var(--text-muted)" }}>
        {formatTime(currentTime)} / {formatTime(duration)}
      </div>

      <div className="controls">
        <button
          className="button-primary"
          disabled={!selected}
          onClick={() => wavesurferRef.current?.playPause()}
        >
          Play / Pause
        </button>

        <button
          className="button-primary"
          disabled={!selected || !!busy}
          onClick={onAnalyze}
        >
          Analyze Song
        </button>

        <select
          className="button-primary"
          disabled={!selected || !!busy}
          value={selectedMode}
          onChange={(e) => setSelectedMode(e.target.value)}
          style={{ marginLeft: "10px" }}
        >
          <option value="">Choose Separation Mode…</option>
          <option value="4stem">4-Stem (Vocals / Drums / Bass / Other)</option>
          <option value="lead_backing">Lead / Backing Vocals</option>
          <option value="harmony">Harmony (Lead + H1 + H2 + H3)</option>
          <option value="keyboard">Keyboard Separation</option>
          <option value="satb">SATB Choir (Soprano / Alto / Tenor / Bass)</option>
        </select>

        <button
          className="button-primary"
          style={{ marginLeft: "10px" }}
          disabled={!selected || !!busy || !selectedMode}
          onClick={handleStartSeparation}
        >
          Start
        </button>
      </div>
    </div>
  );
}