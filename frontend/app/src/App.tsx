import { useEffect, useState } from "react";
import JSZip from "jszip";

import { LibraryPanel } from "./components/LibraryPanel";
import { PlayerPanel } from "./components/PlayerPanel";
import { StemsMixer } from "./components/StemsMixer";
import { AnalysisPanel } from "./components/AnalysisPanel";
import "./styles.css";

type Song = {
  id: number;
  title: string;
  artist?: string | null;
  file_path: string;
};

type Stem = {
  name: string;
  url: string;
};

const API = "http://127.0.0.1:8000";

export default function App() {
  const [songs, setSongs] = useState<Song[]>([]);
  const [selected, setSelected] = useState<Song | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [stems, setStems] = useState<Stem[]>([]);
  const [busy, setBusy] = useState("");
  const [separationProgress, setSeparationProgress] = useState<number | null>(
    null
  );

  async function loadSongs() {
    try {
      const res = await fetch(`${API}/songs/`);
      const data = await res.json();

      setSongs(data);

      if (!selected && data.length > 0) {
        setSelected(data[0]);
      }
    } catch (error) {
      console.error("Failed to load songs:", error);
    }
  }

  async function uploadSong(file: File) {
    const form = new FormData();
    form.append("file", file);

    try {
      setBusy("Uploading...");

      const res = await fetch(`${API}/upload/`, {
        method: "POST",
        body: form,
      });

      if (!res.ok) {
        const err = await res.json();
        alert(err.detail || "Upload failed");
        return;
      }

      await loadSongs();
    } catch (error) {
      console.error(error);
      alert("Upload failed. Check backend terminal.");
    } finally {
      setBusy("");
    }
  }

  async function analyzeSong() {
    if (!selected) return;

    try {
      setBusy("Analyzing...");

      const res = await fetch(`${API}/songs/${selected.id}/analyze`, {
        method: "POST",
      });

      if (!res.ok) {
        alert("Analysis failed. Check backend terminal.");
        return;
      }

      const data = await res.json();
      setAnalysis(data.analysis);
    } catch (error) {
      console.error(error);
      alert("Analysis failed. Check backend terminal.");
    } finally {
      setBusy("");
    }
  }

  async function separateWithMode(mode: string) {
    if (!selected) return;

    setBusy(`Separating (${mode})...`);
    setSeparationProgress(0);

    const interval = setInterval(() => {
      setSeparationProgress((p) => {
        if (p === null) return 0;
        if (p >= 99) return 99;
        return p + 1;
      });
    }, 1000);

    try {
      if (mode === "satb") {
        const form = new FormData();

        const sourceBlob = await fetch(
          `${API}/${selected.file_path.replace("./", "")}`
        ).then((r) => r.blob());

        form.append("file", sourceBlob);

        const res = await fetch(`${API}/separate/satb`, {
          method: "POST",
          body: form,
        });

        if (!res.ok) {
          alert("SATB separation failed.");
          return;
        }

        const zipBlob = await res.blob();
        const zip = await JSZip.loadAsync(zipBlob);

        const soprano = await zip.file("soprano.wav")?.async("blob");
        const alto = await zip.file("alto.wav")?.async("blob");
        const tenor = await zip.file("tenor.wav")?.async("blob");
        const bass = await zip.file("bass.wav")?.async("blob");

        const newStems: Stem[] = [];

        if (soprano) {
          newStems.push({
            name: "soprano",
            url: URL.createObjectURL(soprano),
          });
        }

        if (alto) {
          newStems.push({
            name: "alto",
            url: URL.createObjectURL(alto),
          });
        }

        if (tenor) {
          newStems.push({
            name: "tenor",
            url: URL.createObjectURL(tenor),
          });
        }

        if (bass) {
          newStems.push({
            name: "bass",
            url: URL.createObjectURL(bass),
          });
        }

        setStems(newStems);

        setSeparationProgress(100);
        setTimeout(() => setSeparationProgress(null), 1500);
        return;
      }

      const res = await fetch(
        `${API}/songs/${selected.id}/separate?mode=${mode}`,
        { method: "POST" }
      );

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.detail || "Separation failed.");
        return;
      }

      const data = await res.json();

      if (mode === "4stem") {
        setStems([
          { name: "vocals", url: `${API}/${data.stems_path}/vocals.mp3` },
          { name: "drums", url: `${API}/${data.stems_path}/drums.mp3` },
          { name: "bass", url: `${API}/${data.stems_path}/bass.mp3` },
          { name: "other", url: `${API}/${data.stems_path}/other.mp3` },
        ]);
      }

      if (mode === "lead_backing") {
        setStems([
          { name: "lead_vocals", url: `${API}/${data.stems.lead}` },
          { name: "backing_vocals", url: `${API}/${data.stems.backing}` },
        ]);
      }

      if (mode === "harmony") {
        setStems([
          { name: "lead", url: `${API}/${data.stems.lead}` },
          { name: "harmony1", url: `${API}/${data.stems.harmony1}` },
          { name: "harmony2", url: `${API}/${data.stems.harmony2}` },
          { name: "harmony3", url: `${API}/${data.stems.harmony3}` },
        ]);
      }

      setSeparationProgress(100);
      setTimeout(() => setSeparationProgress(null), 1500);
    } catch (error) {
      console.error(error);
      alert("Separation failed.");
      setSeparationProgress(null);
    } finally {
      clearInterval(interval);
      setBusy("");
    }
  }

  function handleSeparateMode(mode: string) {
    separateWithMode(mode);
  }

  async function exportSATBToProject() {
    if (stems.length === 0) {
      alert("No SATB stems available.");
      return;
    }

    const projectId = "african_wisdom_story";
    const form = new FormData();
    const required = ["soprano", "alto", "tenor", "bass"];

    for (const part of required) {
      const stem = stems.find((s) => s.name.toLowerCase().includes(part));

      if (!stem) {
        alert(`Missing ${part} stem.`);
        return;
      }

      const res = await fetch(stem.url);
      const blob = await res.blob();

      const file = new File([blob], `${part}.wav`, {
        type: "audio/wav",
      });

      form.append(part, file);
    }

    try {
      const res = await fetch(
        `${API}/projects/${projectId}/audio/stems/satb`,
        {
          method: "POST",
          body: form,
        }
      );

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.detail || "Export failed.");
        return;
      }

      const data = await res.json();

      console.log("Export result:", data);
      alert("SATB stems exported to RuoNex project successfully!");
    } catch (error) {
      console.error(error);
      alert("Export failed. Check backend terminal.");
    }
  }

  useEffect(() => {
    loadSongs();
  }, []);

  return (
    <div className="app-root">
      <div className="panel panel-left">
        <LibraryPanel
          songs={songs}
          selected={selected}
          onSelect={(song: Song) => {
            setSelected(song);
            setAnalysis(null);
            setStems([]);
          }}
          onUpload={uploadSong}
        />
      </div>

      <div className="panel panel-center">
        <PlayerPanel
          fileUrl={
            selected ? `${API}/${selected.file_path.replace("./", "")}` : null
          }
          selected={selected}
          busy={busy}
          onAnalyze={analyzeSong}
          onSeparateMode={handleSeparateMode}
        />

        {separationProgress !== null && (
          <div className="progress-box">
            <div className="progress-label">
              {busy || "Processing..."} {separationProgress}%
            </div>

            <div className="progress-track">
              <div
                className="progress-fill"
                style={{ width: `${separationProgress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      <div className="panel panel-right">
        <h2>Details</h2>

        <AnalysisPanel analysis={analysis} />

        {stems.length > 0 && (
          <StemsMixer
            stems={stems}
            onExportSATB={exportSATBToProject}
          />
        )}
      </div>
    </div>
  );
}




