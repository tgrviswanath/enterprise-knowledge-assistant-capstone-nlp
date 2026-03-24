import { useState } from "react";
import { Container, Tabs, Tab, Box, Typography } from "@mui/material";
import KnowledgeBasePage from "./pages/KnowledgeBasePage";
import ChatPage from "./pages/ChatPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import SummaryPage from "./pages/SummaryPage";

export default function App() {
  const [tab, setTab] = useState(0);
  const [docs, setDocs] = useState([]);

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h5" fontWeight="bold" gutterBottom>
        🏢 Enterprise Knowledge Assistant
      </Typography>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Knowledge Base" />
        <Tab label="Chat" />
        <Tab label="Analytics" />
        <Tab label="Summarize" />
      </Tabs>
      <Box>
        {tab === 0 && <KnowledgeBasePage onDocsChange={setDocs} />}
        {tab === 1 && <ChatPage docs={docs} />}
        {tab === 2 && <AnalyticsPage />}
        {tab === 3 && <SummaryPage />}
      </Box>
    </Container>
  );
}
