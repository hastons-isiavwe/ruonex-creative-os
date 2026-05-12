export function AnalysisPanel({ analysis }: { analysis: any }) {
  if (!analysis) {
    return <p className="muted">No analysis yet — click Analyze Song.</p>;
  }

  return (
    <div className="analysis-card">
      <div><strong>BPM:</strong> {analysis.bpm}</div>
      <div><strong>Key:</strong> {analysis.key}</div>

      {analysis.scale && <div><strong>Scale:</strong> {analysis.scale}</div>}
      {analysis.energy && <div><strong>Energy:</strong> {analysis.energy}</div>}

      <div><strong>Duration:</strong> {analysis.duration_seconds}s</div>

      {analysis.sections && (
        <>
          <h3>Sections</h3>
          {analysis.sections.map((s: any, i: number) => (
            <div className="section-row" key={i}>
              <span>{s.name || s.label}</span>
              <small>{s.start}s → {s.end}s</small>
            </div>
          ))}
        </>
      )}
    </div>
  );
}