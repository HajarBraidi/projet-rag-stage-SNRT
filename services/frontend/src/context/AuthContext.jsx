import { createContext, useContext, useState, useEffect } from "react";
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8080";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loadingAuth, setLoadingAuth] = useState(true);

  // Au premier chargement, on essaie de restaurer la session depuis le stockage local
  useEffect(() => {
    const savedToken = localStorage.getItem("snrt_token");
    const savedUser = localStorage.getItem("snrt_user");

    if (savedToken && savedUser) {
      setToken(savedToken);
      setUser(JSON.parse(savedUser));
    }
    setLoadingAuth(false);
  }, []);

  const login = async (email, password) => {
    const res = await axios.post(`${API_URL}/login`, { email, password });
    enregistrerSession(res.data.token, res.data.user);
  };

  const register = async (email, password, nom) => {
    const res = await axios.post(`${API_URL}/register`, { email, password, nom });
    enregistrerSession(res.data.token, res.data.user);
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem("snrt_token");
    localStorage.removeItem("snrt_user");
  };

  const enregistrerSession = (nouveauToken, nouvelUser) => {
    setToken(nouveauToken);
    setUser(nouvelUser);
    localStorage.setItem("snrt_token", nouveauToken);
    localStorage.setItem("snrt_user", JSON.stringify(nouvelUser));
  };

  return (
    <AuthContext.Provider value={{ user, token, loadingAuth, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}