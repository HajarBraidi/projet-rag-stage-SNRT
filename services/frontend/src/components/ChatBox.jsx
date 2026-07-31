import { useState, useRef, useEffect } from "react";
import axios from "axios";
import { useAuth } from "../context/AuthContext";
import { apiAvecToken } from "../utils/api";

// URL du service RAG (main.py / snrt-rag) — distincte de l'API de recherche.
const RAG_API_URL = import.meta.env.VITE_RAG_API_URL || "http://localhost:8090";

function ChatBox() {
  const { token } = useAuth();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingHistorique, setLoadingHistorique] = useState(true);
  const [error, setError] = useState(null);
  const bottomRef = useRef(null);
  const textareaRef = useRef(null);

  // Au montage (y compris après changement d'onglet ou reconnexion), on
  // recharge la conversation depuis le backend, pour ne rien perdre.
  useEffect(() => {
    const chargerConversation = async () => {
      setLoadingHistorique(true);
      try {
        const api = apiAvecToken(token);
        const res = await api.get("/historique", { params: { type: "chat", limit: 100 } });
        const entries = res.data.results || [];

        // Le backend renvoie du plus récent au plus ancien : on inverse
        // pour reconstruire la conversation dans l'ordre chronologique.
        const reconstruite = entries
          .slice()
          .reverse()
          .flatMap((entry) => [
            { role: "user", content: entry.contenu },
            {
              role: "assistant",
              content: entry.reponse,
              sources: entry.sources || [],
            },
          ]);

        setMessages(reconstruite);
      } catch (err) {
        // silencieux : on démarre juste avec une conversation vide
      } finally {
        setLoadingHistorique(false);
      }
    };

    if (token) chargerConversation();
  }, [token]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sauvegarderDansHistorique = (question, reponse, sources) => {
    apiAvecToken(token)
      .post("/historique", {
        type: "chat",
        contenu: question,
        reponse,
        sources,
      })
      .catch(() => {}); // silencieux : ne bloque pas l'UX si ça échoue
  };

  const handleSend = async () => {
    const question = input.trim();
    if (!question || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const res = await axios.post(`${RAG_API_URL}/chat`, {
        question,
        top_k: 5,
      });

      const reponse = res.data.answer;
      const sources = res.data.sources || [];

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: reponse, sources },
      ]);

      sauvegarderDansHistorique(question, reponse, sources);
    } catch (err) {
      setError(
        "Erreur lors de la génération de la réponse. Vérifie que le service RAG (snrt-rag) tourne."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInputChange = (e) => {
    setInput(e.target.value);
    const el = textareaRef.current;
    if (el) {
      el.style.height = "auto";
      el.style.height = Math.min(el.scrollHeight, 140) + "px";
    }
  };

  if (loadingHistorique) {
    return <p className="chat-empty">Chargement de la conversation...</p>;
  }

  return (
    <div className="chat-box">
      <div className="chat-messages">
        {messages.length === 0 && !loading && (
          <p className="chat-empty">
            Pose une question sur les documents et transcriptions SNRT.
          </p>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`chat-message chat-message-${msg.role}`}>
            <div className="chat-bubble">
              <p>{msg.content}</p>

              {msg.role === "assistant" && msg.sources?.length > 0 && (
                <div className="chat-sources">
                  <span className="chat-sources-label">Sources</span>
                  <div className="chat-sources-tags">
                    {msg.sources.map((s, j) => (
                      <span
                        key={j}
                        className={`tag ${s.type_doc === "audio" ? "tag-audio" : "tag-doc"}`}
                      >
                        {s.nom_fichier || s.doc_id}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-message chat-message-assistant">
            <div className="chat-bubble chat-bubble-loading">
              <span className="chat-dot" />
              <span className="chat-dot" />
              <span className="chat-dot" />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {error && <p className="error">{error}</p>}

      <div className="chat-input-bar">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          placeholder="Écris ta question... (Entrée pour envoyer, Maj+Entrée pour une nouvelle ligne)"
          rows={1}
          disabled={loading}
        />
        <button onClick={handleSend} disabled={loading || !input.trim()}>
          Envoyer
        </button>
      </div>
    </div>
  );
}

export default ChatBox;