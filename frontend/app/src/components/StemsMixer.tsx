import React, { useEffect, useRef, useState } from "react";

type Stem = {
  name: string;
  url: string;
};

type Props = {
  stems: Stem[];
  onStartPlayback?: () => void;
  onExportSATB?: () => void;
};

type StemControl = {
  volume: number;
  pan: number;
  mute: boolean;
  solo: boolean;
};

export function StemsMixer({
  stems,
  onStartPlayback,
  onExportSATB,
}: Props) {
  const audioCtxRef = useRef<AudioContext | null>(null);
  const buffersRef = useRef<Record<string, AudioBuffer | null>>({});
  const sourcesRef = useRef<Record<string, AudioBufferSourceNode | null>>({});
  const gainNodesRef = useRef<Record<string, GainNode | null>>({});
  const panNodesRef = useRef<Record<string, StereoPannerNode | null>>({});

  const [controls, setControls] = useState<Record<string, StemControl>>({});
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (!audioCtxRef.current) {
      audioCtxRef.current = new AudioContext();
    }

    return () => {
      stopAll();

      if (audioCtxRef.current) {
        audioCtxRef.current.close();
        audioCtxRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    stopAll();

    buffersRef.current = {};
    sourcesRef.current = {};
    gainNodesRef.current = {};
    panNodesRef.current = {};

    if (!audioCtxRef.current || stems.length === 0) {
      setControls({});
      setIsPlaying(false);
      return;
    }

    const initialControls: Record<string, StemControl> = {};

    stems.forEach((stem) => {
      initialControls[stem.name] = {
        volume: 1,
        pan: 0,
        mute: false,
        solo: false,
      };
    });

    setControls(initialControls);

    let cancelled = false;
    setIsLoading(true);

    const loadAll = async () => {
      const ctx = audioCtxRef.current!;

      for (const stem of stems) {
        try {
          const res = await fetch(stem.url);
          const arr = await res.arrayBuffer();
          const buf = await ctx.decodeAudioData(arr);

          if (!cancelled) {
            buffersRef.current[stem.name] = buf;
          }
        } catch (e) {
          console.error("Failed to load stem", stem.name, e);

          if (!cancelled) {
            buffersRef.current[stem.name] = null;
          }
        }
      }

      if (!cancelled) {
        setIsLoading(false);
      }
    };

    loadAll();

    return () => {
      cancelled = true;
    };
  }, [stems]);

  function stopAll() {
    Object.values(sourcesRef.current).forEach((src) => {
      try {
        src?.stop();
      } catch {
        // Ignore already stopped source
      }
    });

    sourcesRef.current = {};
    setIsPlaying(false);
  }

  function createSourcesAndStart() {
    if (!audioCtxRef.current) return;

    const ctx = audioCtxRef.current;

    stopAll();

    const anySolo = Object.values(controls).some((c) => c.solo);

    stems.forEach((stem) => {
      const buf = buffersRef.current[stem.name];
      if (!buf) return;

      const src = ctx.createBufferSource();
      src.buffer = buf;
      src.loop = true;

      const gain = ctx.createGain();
      const pan = ctx.createStereoPanner();

      const c = controls[stem.name];

      let vol = c?.volume ?? 1;

      if (anySolo) {
        vol = c?.solo ? vol : 0;
      } else if (c?.mute) {
        vol = 0;
      }

      gain.gain.value = vol;
      pan.pan.value = c?.pan ?? 0;

      src.connect(gain).connect(pan).connect(ctx.destination);

      sourcesRef.current[stem.name] = src;
      gainNodesRef.current[stem.name] = gain;
      panNodesRef.current[stem.name] = pan;

      src.start(0);
    });

    setIsPlaying(true);
  }

  function togglePlay() {
    if (isPlaying) {
      stopAll();
      return;
    }

    onStartPlayback?.();

    if (audioCtxRef.current?.state === "suspended") {
      audioCtxRef.current.resume();
    }

    createSourcesAndStart();
  }

  useEffect(() => {
    const anySolo = Object.values(controls).some((c) => c.solo);

    stems.forEach((stem) => {
      const c = controls[stem.name];
      if (!c) return;

      const gain = gainNodesRef.current[stem.name];
      const pan = panNodesRef.current[stem.name];

      if (gain) {
        let vol = c.volume;

        if (anySolo) {
          vol = c.solo ? vol : 0;
        } else if (c.mute) {
          vol = 0;
        }

        gain.gain.value = vol;
      }

      if (pan) {
        pan.pan.value = c.pan;
      }
    });
  }, [controls, stems]);

  function updateControl(stem: string, key: keyof StemControl, value: any) {
    setControls((prev) => ({
      ...prev,
      [stem]: {
        ...prev[stem],
        [key]: value,
      },
    }));
  }

  return (
    <div style={{ padding: "10px" }}>
      <div
        style={{
          display: "flex",
          alignItems: "center",
          marginBottom: "10px",
          gap: "10px",
          flexWrap: "wrap",
        }}
      >
        <h3 style={{ margin: 0 }}>Stems Mixer</h3>

        {onExportSATB && (
          <button
            onClick={onExportSATB}
            style={{
              padding: "8px 12px",
              background: "#22c55e",
              color: "white",
              border: "none",
              borderRadius: "8px",
              cursor: "pointer",
              fontWeight: 700,
            }}
          >
            Export SATB to RuoNex Project
          </button>
        )}

        <button
          onClick={togglePlay}
          disabled={isLoading || stems.length === 0}
          style={{
            padding: "6px 14px",
            borderRadius: "6px",
            border: "none",
            background: isPlaying ? "#a00" : "#0a0",
            opacity: isLoading || stems.length === 0 ? 0.5 : 1,
            color: "white",
            cursor:
              isLoading || stems.length === 0 ? "not-allowed" : "pointer",
          }}
        >
          {isLoading ? "Loading..." : isPlaying ? "Stop" : "Play"}
        </button>
      </div>

      {stems.map((stem) => {
        const c = controls[stem.name];

        if (!c) return null;

        return (
          <div
            key={stem.name}
            style={{
              marginBottom: "20px",
              padding: "10px",
              background: "#222",
              borderRadius: "8px",
              color: "white",
            }}
          >
            <h4 style={{ marginTop: 0, marginBottom: "8px" }}>
              {stem.name.toUpperCase()}
            </h4>

            <div style={{ marginBottom: "6px" }}>
              <label style={{ fontSize: "12px", display: "block" }}>
                Volume
              </label>

              <input
                type="range"
                min={0}
                max={2}
                step={0.01}
                value={c.volume}
                onChange={(e) =>
                  updateControl(stem.name, "volume", Number(e.target.value))
                }
                style={{ width: "100%" }}
              />
            </div>

            <div style={{ marginBottom: "10px" }}>
              <label style={{ fontSize: "12px", display: "block" }}>
                Pan (L/R)
              </label>

              <input
                type="range"
                min={-1}
                max={1}
                step={0.01}
                value={c.pan}
                onChange={(e) =>
                  updateControl(stem.name, "pan", Number(e.target.value))
                }
                style={{ width: "100%" }}
              />
            </div>

            <div>
              <button
                onClick={() => updateControl(stem.name, "mute", !c.mute)}
                style={{
                  marginRight: "10px",
                  background: c.mute ? "#a00" : "#444",
                  color: "white",
                  padding: "5px 10px",
                  borderRadius: "4px",
                  border: "none",
                  cursor: "pointer",
                }}
              >
                {c.mute ? "Unmute" : "Mute"}
              </button>

              <button
                onClick={() => updateControl(stem.name, "solo", !c.solo)}
                style={{
                  background: c.solo ? "#0a0" : "#444",
                  color: "white",
                  padding: "5px 10px",
                  borderRadius: "4px",
                  border: "none",
                  cursor: "pointer",
                }}
              >
                {c.solo ? "Unsolo" : "Solo"}
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}