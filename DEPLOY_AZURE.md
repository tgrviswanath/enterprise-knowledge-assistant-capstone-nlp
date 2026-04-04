# Azure Deployment Guide — Project 22 Enterprise Knowledge Assistant (Capstone)

---

## Azure Services for Enterprise Knowledge Assistant

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Azure OpenAI Service**             | GPT-4 for RAG answer generation — replace Ollama llama3                     | Replace your local Ollama LLM                      |
| **Azure AI Search**                  | Vector knowledge base with semantic ranking — replace FAISS                 | Replace your FAISS vector store                    |
| **Azure AI Language — NER**          | Extract PERSON, ORG, DATE, MONEY entities — replace spaCy                   | Replace your spaCy NER pipeline                    |
| **Azure Cosmos DB**                  | Persistent multi-turn conversation memory per session                        | Replace your in-memory session store               |
| **Azure AI Document Intelligence**   | Extract text from PDF/DOCX/TXT for ingestion                                | Replace PyMuPDF + python-docx                      |

> **Azure OpenAI + Azure AI Search + Cosmos DB + Azure AI Language** together replace your entire FAISS + sentence-transformers + spaCy + Ollama + session store pipeline with fully managed services.

### 2. Host Your Own Stack (Keep Current Architecture)

| Service                        | What it does                                                        | When to use                                           |
|--------------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Azure Container Apps**       | Run your 3 Docker containers (frontend, backend, nlp-service)       | Best match for your current microservice architecture |
| **Azure Container Registry**   | Store your Docker images                                            | Used with Container Apps or AKS                       |

### 3. Supporting Services

| Service                       | Purpose                                                                  |
|-------------------------------|--------------------------------------------------------------------------|
| **Azure Blob Storage**        | Store uploaded PDF/DOCX/TXT documents for the knowledge base             |
| **Azure Key Vault**           | Store API keys and connection strings instead of .env files              |
| **Azure Monitor + App Insights** | Track QA latency, retrieval accuracy, session counts, request volume |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Azure Static Web Apps — React Frontend                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Azure Container Apps — Backend (FastAPI :8000)             │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Container Apps    │    │ Azure OpenAI + Azure AI Search     │
│ NLP Service :8001 │    │ + Azure AI Language + Cosmos DB    │
│ FAISS+spaCy       │    │ Full enterprise managed stack      │
│ +Ollama+sessions  │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
az login
az group create --name rg-enterprise-kb --location uksouth
az extension add --name containerapp --upgrade
```

---

## Step 1 — Create Container Registry and Push Images

```bash
az acr create --resource-group rg-enterprise-kb --name enterprisekbacr --sku Basic --admin-enabled true
az acr login --name enterprisekbacr
ACR=enterprisekbacr.azurecr.io
docker build -f docker/Dockerfile.nlp-service -t $ACR/nlp-service:latest ./nlp-service
docker push $ACR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ACR/backend:latest ./backend
docker push $ACR/backend:latest
```

---

## Step 2 — Create Blob Storage and Cosmos DB

```bash
az storage account create --name enterprisekbdocs --resource-group rg-enterprise-kb --sku Standard_LRS
az storage container create --name documents --account-name enterprisekbdocs

az cosmosdb create --name enterprise-kb-db --resource-group rg-enterprise-kb --kind GlobalDocumentDB --locations regionName=uksouth
az cosmosdb sql database create --account-name enterprise-kb-db --resource-group rg-enterprise-kb --name knowledge
az cosmosdb sql container create --account-name enterprise-kb-db --resource-group rg-enterprise-kb --database-name knowledge --name sessions --partition-key-path /session_id
```

---

## Step 3 — Deploy Container Apps

```bash
az containerapp env create --name enterprise-kb-env --resource-group rg-enterprise-kb --location uksouth

az containerapp create \
  --name nlp-service --resource-group rg-enterprise-kb \
  --environment enterprise-kb-env --image $ACR/nlp-service:latest \
  --registry-server $ACR --target-port 8001 --ingress internal \
  --min-replicas 1 --max-replicas 5 --cpu 2 --memory 4.0Gi

az containerapp create \
  --name backend --resource-group rg-enterprise-kb \
  --environment enterprise-kb-env --image $ACR/backend:latest \
  --registry-server $ACR --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 10 --cpu 1 --memory 2.0Gi \
  --env-vars NLP_SERVICE_URL=http://nlp-service:8001
```

---

## Option B — Use Azure OpenAI + Azure AI Search + Cosmos DB

```python
from openai import AzureOpenAI
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from azure.ai.textanalytics import TextAnalyticsClient
from azure.cosmos import CosmosClient
from azure.core.credentials import AzureKeyCredential

openai_client = AzureOpenAI(azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"), api_key=os.getenv("AZURE_OPENAI_KEY"), api_version="2024-02-01")
search_client = SearchClient(endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"), index_name="knowledge", credential=AzureKeyCredential(os.getenv("AZURE_SEARCH_KEY")))
lang_client = TextAnalyticsClient(endpoint=os.getenv("AZURE_LANGUAGE_ENDPOINT"), credential=AzureKeyCredential(os.getenv("AZURE_LANGUAGE_KEY")))
cosmos_container = CosmosClient(os.getenv("COSMOS_ENDPOINT"), os.getenv("COSMOS_KEY")).get_database_client("knowledge").get_container_client("sessions")

def ask(session_id: str, question: str) -> dict:
    # Load history
    try:
        history = cosmos_container.read_item(session_id, session_id).get("history", [])[-10:]
    except Exception:
        history = []
    # Embed + retrieve
    q_embedding = openai_client.embeddings.create(input=question, model="text-embedding-ada-002").data[0].embedding
    vq = VectorizedQuery(vector=q_embedding, k_nearest_neighbors=4, fields="embedding")
    chunks = [r["content"] for r in search_client.search(search_text=None, vector_queries=[vq])]
    context = "\n\n".join(chunks)
    # Generate
    messages = [{"role": "system", "content": f"Answer using this context: {context}"}]
    messages.extend(history)
    messages.append({"role": "user", "content": question})
    response = openai_client.chat.completions.create(model="gpt-4", messages=messages)
    answer = response.choices[0].message.content
    history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": answer}])
    cosmos_container.upsert_item({"id": session_id, "session_id": session_id, "history": history})
    return {"answer": answer, "sources": chunks}

def extract_entities(text: str) -> dict:
    result = lang_client.recognize_entities([text[:5120]])[0]
    entities = {}
    for entity in result.entities:
        entities.setdefault(entity.category, []).append(entity.text)
    return entities
```

---

## Estimated Monthly Cost

| Service                  | Tier      | Est. Cost          |
|--------------------------|-----------|--------------------|
| Container Apps (backend) | 1 vCPU    | ~$15–20/month      |
| Container Apps (nlp-svc) | 2 vCPU    | ~$25–35/month      |
| Container Registry       | Basic     | ~$5/month          |
| Static Web Apps          | Free      | $0                 |
| Azure AI Search          | Basic     | ~$75/month         |
| Azure OpenAI (GPT-4)     | Pay per token | ~$15–40/month  |
| Cosmos DB                | Serverless| ~$1–5/month        |
| **Total (Option A)**     |           | **~$45–60/month**  |
| **Total (Option B)**     |           | **~$111–155/month**|

For exact estimates → https://calculator.azure.com

---

## Teardown

```bash
az group delete --name rg-enterprise-kb --yes --no-wait
```
