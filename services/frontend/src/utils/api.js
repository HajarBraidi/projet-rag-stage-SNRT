import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8080";

export function apiAvecToken(token) {
  return axios.create({
    baseURL: API_URL,
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
}