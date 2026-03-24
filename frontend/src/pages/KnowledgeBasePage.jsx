import { useState, useEffect } from "react";
import {
  Box, Typography, Button, Paper, Table, TableHead, TableRow,
  TableCell, TableBody, CircularProgress, Alert, Grid, Chip
} from "@mui/material";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import { ingestDoc, getDocuments, getStats } from "../services/api";

function StatCard({ label, value }) {
  return (
    <Paper sx={{ p: 2, textAlign: "center" }}>
      <Typography variant="h4" color="primary">{value}</Typography>
      <Typography variant="caption" color="text.secondary">{label}</Typography>
    </Paper>
  );
}

export default function KnowledgeBasePage({ onDocsChange }) {
  const [docs, setDocs] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState("");

  const refresh = async () => {
    const [d, s] = await Promise.all([getDocuments(), getStats()]);
    setDocs(d.data);
    setStats(s.data);
    onDocsChange?.(d.data);
  };

  useEffect(() => { refresh(); }, []);

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setLoading(true);
    setMsg("");
    try {
      const { data } = await ingestDoc(file);
      setMsg(`✅ "${data.filename}" ingested — ${data.chunks} chunks`);
      await refresh();
    } catch (err) {
      setMsg(`❌ ${err.response?.data?.detail || "Upload failed"}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Knowledge Base</Typography>

      {stats && (
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid item xs={4}><StatCard label="Documents" value={stats.total_documents} /></Grid>
          <Grid item xs={4}><StatCard label="Chunks" value={stats.total_chunks} /></Grid>
          <Grid item xs={4}><StatCard label="Index Size" value={stats.index_size} /></Grid>
        </Grid>
      )}

      <Button variant="outlined" component="label" startIcon={<UploadFileIcon />} disabled={loading} sx={{ mb: 2 }}>
        Upload Document (PDF / DOCX / TXT)
        <input type="file" hidden accept=".pdf,.docx,.txt" onChange={handleUpload} />
      </Button>
      {loading && <CircularProgress size={20} sx={{ ml: 2 }} />}
      {msg && <Alert severity={msg.startsWith("✅") ? "success" : "error"} sx={{ mt: 1, mb: 2 }}>{msg}</Alert>}

      {docs.length === 0 ? (
        <Typography color="text.secondary">No documents yet. Upload to get started.</Typography>
      ) : (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Filename</TableCell>
              <TableCell>Chunks</TableCell>
              <TableCell>Characters</TableCell>
              <TableCell>Doc ID</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {docs.map((d) => (
              <TableRow key={d.doc_id}>
                <TableCell>{d.name}</TableCell>
                <TableCell>{d.chunk_count}</TableCell>
                <TableCell>{d.char_count?.toLocaleString()}</TableCell>
                <TableCell sx={{ fontFamily: "monospace", fontSize: 11 }}>{d.doc_id.slice(0, 8)}…</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Box>
  );
}
