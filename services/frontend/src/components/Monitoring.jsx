import { useState, useEffect, useRef } from "react";
import { useAuth } from "../context/AuthContext";
import { apiAvecToken } from "../utils/api";

const INTERVALLE_RAFRAICHISSEMENT_MS = 10000; // 10 secondes

export default function Monitoring() {
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [derniereMaj, setDerniereMaj] = useState(null);
  const intervalRef = useRef(null);

  const charger = async (silencieux = false) => {
    if (!silencieux) setLoading(true);
    setError(null);
    try {
      const api = apiAvecToken(token);
      const res = await api.get("/monitoring/status");
      setData(res.data);
      setDerniereMaj(new Date());
    } catch (err) {
      setError("Impossible de charger le statut des services.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    charger();
    intervalRef.current = setInterval(() => charger(true), INTERVALLE_RAFRAICHISSEMENT_MS);
    return () => clearInterval(intervalRef.current);
  }, [token]);

  if (loading) return <p className="chat-empty">Vérification des services...</p>;
  if (error) return <p className="error">{error}</p>;
  if (!data) return null;

  const tousUp = data.total_up === data.total;

  return (
    <div className="monitoring">
      <div className={`monitoring-summary ${tousUp ? "monitoring-ok" : "monitoring-warning"}`}>
        <span className="monitoring-summary-count">
          {data.total_up} / {data.total} services opérationnels
        </span>
        {derniereMaj && (
          <span className="monitoring-refresh-time">
            Dernière vérification : {derniereMaj.toLocaleTimeString("fr-FR")}
          </span>
        )}
      </div>

      <div className="monitoring-grid">
        {data.services.map((service) => (
          <div
            key={service.nom}
            className={`monitoring-card ${service.statut === "up" ? "monitoring-up" : "monitoring-down"}`}
          >
            <div className="monitoring-card-header">
              <span className="monitoring-dot" />
              <span className="monitoring-nom">{service.nom}</span>
            </div>
            <div className="monitoring-details">
              <span className="monitoring-statut">
                {service.statut === "up" ? "En ligne" : "Hors ligne"}
              </span>
              {service.temps_reponse_ms != null && (
                <span className="monitoring-temps">{service.temps_reponse_ms} ms</span>
              )}
            </div>
            {service.erreur && (
              <p className="monitoring-erreur" title={service.erreur}>
                {service.erreur}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}