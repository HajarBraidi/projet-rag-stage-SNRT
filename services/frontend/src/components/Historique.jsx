import { useState, useEffect } from "react";
import { useAuth } from "../context/AuthContext";
import { apiAvecToken } from "../utils/api";

export default function Historique({ onRejouer }) {
  const { token } = useAuth();
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);

  const chargerHistorique = async () => {
    setLoading(true);
    try {
      const api = apiAvecToken(token);
      const res = await api.get("/historique");
      setEntries(res.data.results || []);
    } catch (err) {
      // silencieux : l'historique n'est pas critique pour l'usage principal
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    chargerHistorique();
  }, []);

  const supprimer = async (id) => {
    try {
      const api = apiAvecToken(token);
      await api.delete(`/historique/${id}`);
      setEntries((prev) => prev.filter((e) => e._id !== id));
    } catch (err) {
      // silencieux
    }
  };

  const formatDate = (isoString) => {
    const d = new Date(isoString);
    return d.toLocaleDateString("fr-FR", {
      day: "2-digit", month: "2-digit", year: "numeric",
      hour: "2-digit", minute: "2-digit"
    });
  };

  if (loading) return <p className="chat-empty">Chargement de l'historique...</p>;

  if (entries.length === 0) {
    return <p className="chat-empty">Aucun historique pour le moment.</p>;
  }

  return (
    <div className="historique-list">
      {entries.map((entry) => (
        <div key={entry._id} className="historique-item">
          <div className="historique-content" onClick={() => onRejouer?.(entry)}>
            <span className={`badge ${entry.type === "chat" ? "badge-audio" : "badge-doc"}`}>
              {entry.type === "chat" ? "Chat" : "Recherche"}
            </span>
            <p className="historique-texte">{entry.contenu}</p>
            {entry.total_resultats != null && (
              <span className="historique-meta">{entry.total_resultats} résultat(s)</span>
            )}
            <span className="historique-date">{formatDate(entry.date)}</span>
          </div>
          <button className="historique-delete" onClick={() => supprimer(entry._id)}>
            ✕
          </button>
        </div>
      ))}
    </div>
  );
}