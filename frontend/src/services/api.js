import axios from "axios";

const api = axios.create({ baseURL: process.env.REACT_APP_API_URL });

export const ingestDoc = (file) => {
  const form = new FormData();
  form.append("file", file);
  return api.post("/ingest", form);
};

export const summarizeDoc = (file) => {
  const form = new FormData();
  form.append("file", file);
  return api.post("/summarize-doc", form);
};

export const getDocuments = () => api.get("/documents");
export const getStats = () => api.get("/stats");
export const searchDocs = (query, top_k = 5, doc_id = null) =>
  api.post("/search", { query, top_k, doc_id });
export const askQuestion = (query, session_id = null, doc_id = null) =>
  api.post("/ask", { query, session_id, doc_id });
export const newSession = () => api.post("/sessions");
export const getSessions = () => api.get("/sessions");
export const getHistory = (sid) => api.get(`/sessions/${sid}/history`);
export const extractNER = (text) => api.post("/ner", { text });
export const summarizeText = (text, num_sentences = 5) =>
  api.post("/summarize", { text, num_sentences });
