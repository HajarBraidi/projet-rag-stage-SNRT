import { useState, useEffect } from "react";
import {
  PieChart, Pie, Cell, Tooltip, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  LineChart, Line, ResponsiveContainer
} from "recharts";
import { useAuth } from "../context/AuthContext";
import { apiAvecToken } from "../utils/api";

const COULEURS = ["#c1272d", "#1b5faa", "#e0454b", "#6fa8e8", "#8b93a7"];

export default function Dashboard() {
  const { token } = useAuth();
  const [global, setGlobal] = useState(null);
  const [personnel, setPersonnel] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const charger = async () => {
      setLoading(true);
      setError(null);
      try {
        const api = apiAvecToken(token);
        const [resGlobal, resPersonnel] = await Promise.all([
          api.get("/dashboard/global"),
          api.get("/dashboard/personnel"),
        ]);
        setGlobal(resGlobal.data);
        setPersonnel(resPersonnel.data);
      } catch (err) {
        setError("Erreur lors du chargement du dashboard.");
      } finally {
        setLoading(false);
      }
    };
    if (token) charger();
  }, [token]);

  if (loading) return <p className="chat-empty">Chargement du dashboard...</p>;
  if (error) return <p className="error">{error}</p>;
  if (!global || !personnel) return null;

  return (
    <div className="dashboard">
      <section className="dashboard-section">
        <h2 className="dashboard-title">Vue d'ensemble du corpus</h2>

        <div className="dashboard-grid">
          <div className="dashboard-card">
            <h3>Répartition par type</h3>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={global.par_type}
                  dataKey="total"
                  nameKey="type"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={(entry) => `${entry.type}: ${entry.total}`}
                >
                  {global.par_type.map((_, i) => (
                    <Cell key={i} fill={COULEURS[i % COULEURS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="dashboard-card">
            <h3>Répartition par langue</h3>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={global.par_langue}
                  dataKey="total"
                  nameKey="langue"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={(entry) => `${entry.langue}: ${entry.total}`}
                >
                  {global.par_langue.map((_, i) => (
                    <Cell key={i} fill={COULEURS[i % COULEURS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="dashboard-card dashboard-card-wide">
          <h3>Évolution de l'ingestion dans le temps</h3>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={global.evolution}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
              <XAxis dataKey="date" stroke="#8b93a7" fontSize={12} />
              <YAxis stroke="#8b93a7" fontSize={12} allowDecimals={false} />
              <Tooltip />
              <Line type="monotone" dataKey="total" stroke="#c1272d" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="dashboard-section">
        <h2 className="dashboard-title">Mon activité</h2>

        <p className="stats-line">
          {personnel.total_activite} action(s) au total
        </p>

        <div className="dashboard-grid">
          <div className="dashboard-card">
            <h3>Recherches vs Chat</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={personnel.par_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                <XAxis dataKey="type" stroke="#8b93a7" fontSize={12} />
                <YAxis stroke="#8b93a7" fontSize={12} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="total" fill="#1b5faa" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="dashboard-card">
            <h3>Mon activité dans le temps</h3>
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={personnel.evolution}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                <XAxis dataKey="date" stroke="#8b93a7" fontSize={12} />
                <YAxis stroke="#8b93a7" fontSize={12} allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="total" stroke="#e0454b" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>
    </div>
  );
}