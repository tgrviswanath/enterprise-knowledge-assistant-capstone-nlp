import { useState, useRef, useEffect } from "react";
import {
  Box, Typography, TextField, Button, Paper, CircularProgress,
  Chip, Select, MenuItem, FormControl, InputLabel, Divider, Alert
} from "@mui/material";
import SendIcon from "@mui/icons-material/Send";
import { askQuestion, newSession } from "../services/api";

export default function ChatPage({ docs }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [docFilter, setDocFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    newSession().then(({ data }) => setSessionId(data.session_id));
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const query = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: query }]);
    setLoading(true);
    try {
      const { data } = await askQuestion(query, sessionId, docFilter || null);
      setMessages((m) => [...m, { role: "assistant", content: data.answer, sources: data.sources }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${err.response?.data?.detail || "Request failed"}`, sources: [] }]);
    } finally {
      setLoading(false);
    }
  };

  const handleNewSession = async () => {
    const { data } = await newSession();
    setSessionId(data.session_id);
    setMessages([]);
  };

  return (
    <Box sx={{ display: "flex", flexDirection: "column", height: "75vh" }}>
      <Box sx={{ display: "flex", gap: 2, mb: 2, alignItems: "center", flexWrap: "wrap" }}>
        <Typography variant="h6">Chat</Typography>
        {docs?.length > 0 && (
          <FormControl size="small" sx={{ minWidth: 200 }}>
            <InputLabel>Filter by document</InputLabel>
            <Select value={docFilter} label="Filter by document" onChange={(e) => setDocFilter(e.target.value)}>
              <MenuItem value="">All documents</MenuItem>
              {docs.map((d) => <MenuItem key={d.doc_id} value={d.doc_id}>{d.name}</MenuItem>)}
            </Select>
          </FormControl>
        )}
        <Button size="small" variant="outlined" onClick={handleNewSession}>New Session</Button>
        {sessionId && <Chip label={`Session: ${sessionId.slice(0, 8)}…`} size="small" variant="outlined" />}
      </Box>

      {messages.length === 0 && (
        <Alert severity="info" sx={{ mb: 2 }}>Upload documents in the Knowledge Base tab, then ask questions here.</Alert>
      )}

      <Paper variant="outlined" sx={{ flex: 1, overflowY: "auto", p: 2, mb: 2 }}>
        {messages.map((m, i) => (
          <Box key={i} sx={{ mb: 2, display: "flex", flexDirection: "column", alignItems: m.role === "user" ? "flex-end" : "flex-start" }}>
            <Paper
              sx={{
                p: 1.5, maxWidth: "80%",
                bgcolor: m.role === "user" ? "primary.main" : "grey.100",
                color: m.role === "user" ? "white" : "text.primary",
              }}
            >
              <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>{m.content}</Typography>
            </Paper>
            {m.sources?.length > 0 && (
              <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap", mt: 0.5 }}>
                {m.sources.map((s, j) => (
                  <Chip key={j} label={`${s.doc_name} (${s.score})`} size="small" variant="outlined" />
                ))}
              </Box>
            )}
          </Box>
        ))}
        {loading && <CircularProgress size={20} />}
        <div ref={bottomRef} />
      </Paper>

      <Box sx={{ display: "flex", gap: 1 }}>
        <TextField
          fullWidth size="small"
          placeholder="Ask a question about your documents…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
          disabled={loading}
        />
        <Button variant="contained" onClick={handleSend} disabled={loading || !input.trim()} endIcon={<SendIcon />}>
          Send
        </Button>
      </Box>
    </Box>
  );
}
