import { useState } from "react";
import {
  Box, Typography, TextField, Button, Paper, Chip, CircularProgress,
  Tabs, Tab, Table, TableHead, TableRow, TableCell, TableBody, Alert
} from "@mui/material";
import { extractNER, searchDocs } from "../services/api";

const ENTITY_COLORS = {
  PERSON: "primary", ORG: "secondary", GPE: "success",
  DATE: "warning", MONEY: "error", PRODUCT: "info", LAW: "default", EVENT: "default",
};

export default function AnalyticsPage() {
  const [tab, setTab] = useState(0);
  const [text, setText] = useState("");
  const [query, setQuery] = useState("");
  const [nerResult, setNerResult] = useState(null);
  const [searchResult, setSearchResult] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleNER = async () => {
    if (!text.trim()) return;
    setLoading(true); setError("");
    try {
      const { data } = await extractNER(text);
      setNerResult(data);
    } catch (e) {
      setError(e.response?.data?.detail || "NER failed");
    } finally { setLoading(false); }
  };

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true); setError("");
    try {
      const { data } = await searchDocs(query, 8);
      setSearchResult(data);
    } catch (e) {
      setError(e.response?.data?.detail || "Search failed");
    } finally { setLoading(false); }
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Analytics</Typography>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Named Entity Recognition" />
        <Tab label="Semantic Search" />
      </Tabs>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {tab === 0 && (
        <Box>
          <TextField fullWidth multiline rows={4} label="Paste text for NER" value={text}
            onChange={(e) => setText(e.target.value)} sx={{ mb: 2 }} />
          <Button variant="contained" onClick={handleNER} disabled={loading || !text.trim()}>
            {loading ? <CircularProgress size={20} /> : "Extract Entities"}
          </Button>
          {nerResult && (
            <Paper sx={{ p: 2, mt: 3 }}>
              {Object.entries(nerResult).map(([type, entities]) => (
                <Box key={type} sx={{ mb: 1.5 }}>
                  <Typography variant="caption" color="text.secondary" fontWeight="bold">{type}</Typography>
                  <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap", mt: 0.5 }}>
                    {entities.map((e) => (
                      <Chip key={e} label={e} size="small" color={ENTITY_COLORS[type] || "default"} />
                    ))}
                  </Box>
                </Box>
              ))}
              {Object.keys(nerResult).length === 0 && (
                <Typography color="text.secondary">No entities found.</Typography>
              )}
            </Paper>
          )}
        </Box>
      )}

      {tab === 1 && (
        <Box>
          <Box sx={{ display: "flex", gap: 1, mb: 2 }}>
            <TextField fullWidth size="small" label="Search query" value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()} />
            <Button variant="contained" onClick={handleSearch} disabled={loading || !query.trim()}>
              {loading ? <CircularProgress size={20} /> : "Search"}
            </Button>
          </Box>
          {searchResult.length > 0 && (
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Document</TableCell>
                  <TableCell>Score</TableCell>
                  <TableCell>Excerpt</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {searchResult.map((r, i) => (
                  <TableRow key={i}>
                    <TableCell><Chip label={r.doc_name} size="small" /></TableCell>
                    <TableCell>{r.score.toFixed(3)}</TableCell>
                    <TableCell sx={{ maxWidth: 400 }}>
                      <Typography variant="body2" noWrap>{r.text}</Typography>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
          {searchResult.length === 0 && query && !loading && (
            <Typography color="text.secondary">No results. Upload documents first.</Typography>
          )}
        </Box>
      )}
    </Box>
  );
}
