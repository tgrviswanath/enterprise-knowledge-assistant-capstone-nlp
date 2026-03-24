import { useState } from "react";
import {
  Box, Typography, TextField, Button, Paper, CircularProgress,
  Slider, Alert, Tabs, Tab
} from "@mui/material";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { summarizeText, summarizeDoc } from "../services/api";

export default function SummaryPage() {
  const [tab, setTab] = useState(0);
  const [text, setText] = useState("");
  const [sentences, setSentences] = useState(5);
  const [result, setResult] = useState("");
  const [charCount, setCharCount] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleTextSummarize = async () => {
    setLoading(true); setError(""); setResult("");
    try {
      const { data } = await summarizeText(text, sentences);
      setResult(data.summary);
    } catch (e) {
      setError(e.response?.data?.detail || "Summarization failed");
    } finally { setLoading(false); }
  };

  const handleDocSummarize = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setLoading(true); setError(""); setResult("");
    try {
      const { data } = await summarizeDoc(file);
      setResult(data.summary);
      setCharCount(data.char_count);
    } catch (e) {
      setError(e.response?.data?.detail || "Summarization failed");
    } finally { setLoading(false); }
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Summarization</Typography>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Paste Text" />
        <Tab label="Upload Document" />
      </Tabs>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Box sx={{ mb: 2 }}>
        <Typography variant="body2" gutterBottom>Sentences in summary: {sentences}</Typography>
        <Slider value={sentences} min={2} max={10} step={1}
          onChange={(_, v) => setSentences(v)} sx={{ maxWidth: 300 }} />
      </Box>

      {tab === 0 && (
        <>
          <TextField fullWidth multiline rows={6} label="Paste text to summarize"
            value={text} onChange={(e) => setText(e.target.value)} sx={{ mb: 2 }} />
          <Button variant="contained" onClick={handleTextSummarize} disabled={loading || !text.trim()}>
            {loading ? <CircularProgress size={20} /> : "Summarize"}
          </Button>
        </>
      )}

      {tab === 1 && (
        <Button variant="outlined" component="label" startIcon={<UploadFileIcon />} disabled={loading}>
          Upload & Summarize (PDF / DOCX / TXT)
          <input type="file" hidden accept=".pdf,.docx,.txt" onChange={handleDocSummarize} />
        </Button>
      )}

      {loading && <Box sx={{ mt: 2 }}><CircularProgress size={24} /></Box>}

      {result && (
        <Paper sx={{ p: 2, mt: 3 }}>
          {charCount && (
            <Typography variant="caption" color="text.secondary" display="block" gutterBottom>
              Original: {charCount.toLocaleString()} characters
            </Typography>
          )}
          <Typography variant="body1" sx={{ whiteSpace: "pre-wrap" }}>{result}</Typography>
        </Paper>
      )}
    </Box>
  );
}
