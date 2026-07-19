export default function ResultCard({ doc }) {
  return (
    <div className="result-card">
      <div className="result-header">
        <h3>{doc.nom_fichier}</h3>
        <span className={`badge ${doc.type_doc === "audio" ? "badge-audio" : "badge-doc"}`}>
          {doc.type_doc || "document"}
        </span>
      </div>

      {doc.resume && <p className="resume">{doc.resume}</p>}

      {doc.topics && doc.topics.length > 0 && (
        <div className="topics">
          {doc.topics.map((t, i) => (
            <span key={i} className="tag">{t}</span>
          ))}
        </div>
      )}

      {doc.extraits && doc.extraits.length > 0 && (
        <div className="extraits">
          {doc.extraits.map((snippet, i) => (
            <p key={i} dangerouslySetInnerHTML={{ __html: snippet }} />
          ))}
        </div>
      )}

      <div className="score">Score: {doc.score?.toFixed(2)}</div>
    </div>
  );
}