import React from "react";

type Song = {
  id: number;
  title: string;
  file_path: string;
};

export function LibraryPanel({
  songs,
  selected,
  onSelect,
  onUpload,
}: {
  songs: Song[];
  selected: Song | null;
  onSelect: (song: Song) => void;
  onUpload: (file: File) => void;
}) {
  return (
    <div>
      <h2>Library</h2>

      <label className="button-primary" style={{ cursor: "pointer" }}>
        Upload
        <input
          type="file"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) onUpload(file);
          }}
        />
      </label>

      <div style={{ marginTop: 16 }}>
        {songs.map((song) => (
          <div
            key={song.id}
            className="song-item"
            style={{
              borderColor:
                selected?.id === song.id ? "var(--accent)" : "transparent",
              background:
                selected?.id === song.id ? "rgba(245,166,35,0.1)" : "var(--surface)",
            }}
            onClick={() => onSelect(song)}
          >
            <div>{song.title}</div>
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              {song.file_path}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
