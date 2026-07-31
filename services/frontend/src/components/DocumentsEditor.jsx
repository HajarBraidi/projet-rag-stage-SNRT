import { useState, useEffect } from "react";
import { useAuth } from "../context/AuthContext";
import { apiAvecToken } from "../utils/api";

export default function DocumentsEditor() {
  const { token } = useAuth();
  const [typeDoc, setTypeDoc] = useState("document"); // "document" | "audio"
  const [documents, setDocuments] = useState([]);
  const [total, setTotal] = useState(0);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [loadingListe, setLoadingListe] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState(null);

  // Champs éditables (chaînes simples ; topics/mots_cles gérés en texte séparé par virgules)
  const [texte, setTexte] = useState("");
  const [resume, setResume] = useState("");
  const [topics, setTopics] = useState("");
  const [motsCles, setMotsCles] = useState("");
  const [sauvegardeMessage, setSauvegardeMessage] = useState(null);

  const chargerListe = async () => {
    setLoadingListe(true);
    setError(null);
    try {
      const api = apiAvecToken(token);
      const res = await api.get("/documents", { params: { type_doc: typeDoc, limit: 50 } });
      setDocuments(res.data.results || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      setError("Erreur lors du chargement de la liste des documents.");
    } finally {
      setLoadingListe(false);
    }
  };

  useEffect(() => {
    chargerListe();
    setSelectedDoc(null);
  }, [typeDoc]);

  const ouvrirDocument = async (docId) => {
    setLoadingDetail(true);
    setSauvegardeMessage(null);
    try {
      const api = apiAvecToken(token);
      const res = await api.get(`/documents/${docId}`);
      const doc = res.data;
      setSelectedDoc(doc);
      setTexte(doc.texte || "");
      setResume(doc.resume || "");
      setTopics((doc.topics || []).join(", "));
      setMotsCles((doc.mots_cles || []).join(", "));
    } catch (err) {
      setError("Erreur lors du chargement du document.");
    } finally {
      setLoadingDetail(false);
    }
  };

  const sauvegarder = async () => {
    if (!selectedDoc) return;
    setSauvegardeMessage(null);
    try {
      const api = apiAvecToken(token);
      const payload = {
        texte,
        resume,
        topics: topics.split(",").map((t) => t.trim()).filter(Boolean),
        mots_cles: motsCles.split(",").map((m) => m.trim()).filter(Boolean),
      };
      const res = await api.put(`/documents/${selectedDoc._id}`, payload);
      setSelectedDoc(res.data);
      setSauvegardeMessage("Modifications enregistrées.");
    } catch (err) {
      setSauvegardeMessage("Erreur lors de la sauvegarde.");
    }
  };

  const estMusique = selectedDoc?.type_contenu === "musique" || selectedDoc?.categorie_audio === "musique";

  return (
    <div className="documents-editor">
      <div className="documents-filter">
        <button
          className={typeDoc === "document" ? "mode-tab active" : "mode-tab"}
          onClick={() => setTypeDoc("document")}
        >
          Documents texte
        </button>
        <button
          className={typeDoc === "audio" ? "mode-tab active" : "mode-tab"}
          onClick={() => setTypeDoc("audio")}
        >
          Audio
        </button>
      </div>

      {error && <p className="error">{error}</p>}

      <div className="documents-layout">
        {/* Liste */}
        <div className="documents-list">
          <p className="results-count">{total} document(s)</p>

          {loadingListe && <p className="chat-empty">Chargement...</p>}

          {!loadingListe && documents.map((doc) => (
            <div
              key={doc._id}
              className={`documents-list-item ${selectedDoc?._id === doc._id ? "active" : ""}`}
              onClick={() => ouvrirDocument(doc._id)}
            >
              <span className="documents-list-nom">{doc.nom_fichier}</span>
              {doc.langue && <span className="tag">{doc.langue}</span>}
            </div>
          ))}
        </div>

        {/* Détail éditable */}
        <div className="documents-detail">
          {!selectedDoc && !loadingDetail && (
            <p className="chat-empty">Sélectionne un document dans la liste.</p>
          )}

          {loadingDetail && <p className="chat-empty">Chargement du document...</p>}

          {selectedDoc && !loadingDetail && (
            <>
              <h3 className="documents-detail-titre">{selectedDoc.nom_fichier}</h3>

              {estMusique ? (
                <div className="documents-musique-notice">
                  <span className="badge badge-audio">MUSIQUE</span>
                  <p>
                    Ce fichier audio a été identifié comme de la musique (pas de parole).
                    Aucune transcription n'est disponible pour ce type de contenu.
                  </p>
                </div>
              ) : (
                <>
                  <label className="documents-label">Texte extrait / transcription</label>
                  <textarea
                    className="documents-textarea"
                    value={texte}
                    onChange={(e) => setTexte(e.target.value)}
                    rows={10}
                  />

                  <label className="documents-label">Résumé</label>
                  <textarea
                    className="documents-textarea"
                    value={resume}
                    onChange={(e) => setResume(e.target.value)}
                    rows={3}
                  />

                  <label className="documents-label">Topics (séparés par des virgules)</label>
                  <input
                    className="documents-input"
                    value={topics}
                    onChange={(e) => setTopics(e.target.value)}
                  />

                  <label className="documents-label">Mots-clés (séparés par des virgules)</label>
                  <input
                    className="documents-input"
                    value={motsCles}
                    onChange={(e) => setMotsCles(e.target.value)}
                  />

                  <button className="documents-save-btn" onClick={sauvegarder}>
                    Enregistrer les modifications
                  </button>

                  {sauvegardeMessage && (
                    <p className="documents-save-message">{sauvegardeMessage}</p>
                  )}
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}