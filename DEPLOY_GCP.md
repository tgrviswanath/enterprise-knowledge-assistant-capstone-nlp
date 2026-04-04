# GCP Deployment Guide — Project 22 Enterprise Knowledge Assistant (Capstone)

---

## GCP Services for Enterprise Knowledge Assistant

### 1. Ready-to-Use AI (No Model Needed)

| Service                              | What it does                                                                 | When to use                                        |
|--------------------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Vertex AI Gemini**                 | Gemini Pro for RAG answer generation — replace Ollama llama3                | Replace your local Ollama LLM                      |
| **Vertex AI Search**                 | Managed RAG pipeline with semantic search — replace FAISS                   | Replace your FAISS vector store                    |
| **Cloud Natural Language API**       | NER for PERSON, ORG, DATE, MONEY entities — replace spaCy                   | Replace your spaCy NER pipeline                    |
| **Firestore**                        | Persistent multi-turn conversation memory per session                        | Replace your in-memory session store               |
| **Cloud Document AI**                | Extract text from PDF/DOCX/TXT for ingestion                                | Replace PyMuPDF + python-docx                      |

> **Vertex AI Gemini + Vertex AI Search + Firestore + Cloud Natural Language** together replace your entire FAISS + sentence-transformers + spaCy + Ollama + session store pipeline with fully managed services.

### 2. Host Your Own Stack (Keep Current Architecture)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **Cloud Run**              | Run backend + nlp-service containers — serverless, scales to zero   | Best match for your current microservice architecture |
| **Artifact Registry**      | Store your Docker images                                            | Used with Cloud Run or GKE                            |

### 3. Supporting Services

| Service                        | Purpose                                                                   |
|--------------------------------|---------------------------------------------------------------------------|
| **Cloud Storage**              | Store uploaded PDF/DOCX/TXT documents for the knowledge base              |
| **Secret Manager**             | Store API keys and connection strings instead of .env files               |
| **Cloud Monitoring + Logging** | Track QA latency, retrieval accuracy, session counts, request volume      |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Firebase Hosting — React Frontend                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  Cloud Run — Backend (FastAPI :8000)                        │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal HTTPS
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ Cloud Run         │    │ Vertex AI Search + Gemini          │
│ NLP Service :8001 │    │ + Cloud NL API + Firestore         │
│ FAISS+spaCy       │    │ Full enterprise managed stack      │
│ +Ollama+sessions  │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
gcloud auth login
gcloud projects create enterprise-kb-project --name="Enterprise Knowledge Assistant"
gcloud config set project enterprise-kb-project
gcloud services enable run.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com language.googleapis.com \
  documentai.googleapis.com aiplatform.googleapis.com \
  discoveryengine.googleapis.com firestore.googleapis.com \
  storage.googleapis.com cloudbuild.googleapis.com
```

---

## Step 1 — Create Artifact Registry and Push Images

```bash
GCP_REGION=europe-west2
gcloud artifacts repositories create enterprise-kb-repo \
  --repository-format=docker --location=$GCP_REGION
gcloud auth configure-docker $GCP_REGION-docker.pkg.dev
AR=$GCP_REGION-docker.pkg.dev/enterprise-kb-project/enterprise-kb-repo
docker build -f docker/Dockerfile.nlp-service -t $AR/nlp-service:latest ./nlp-service
docker push $AR/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $AR/backend:latest ./backend
docker push $AR/backend:latest
```

---

## Step 2 — Create Cloud Storage and Firestore

```bash
gsutil mb -l $GCP_REGION gs://enterprise-kb-docs-enterprise-kb-project
gcloud firestore databases create --location=europe-west2
```

---

## Step 3 — Deploy to Cloud Run

```bash
gcloud run deploy nlp-service \
  --image $AR/nlp-service:latest --region $GCP_REGION \
  --port 8001 --no-allow-unauthenticated \
  --min-instances 1 --max-instances 5 --memory 4Gi --cpu 2

NLP_URL=$(gcloud run services describe nlp-service --region $GCP_REGION --format "value(status.url)")

gcloud run deploy backend \
  --image $AR/backend:latest --region $GCP_REGION \
  --port 8000 --allow-unauthenticated \
  --min-instances 1 --max-instances 10 --memory 2Gi --cpu 1 \
  --set-env-vars NLP_SERVICE_URL=$NLP_URL
```

---

## Option B — Use Vertex AI Search + Gemini + Firestore

```python
import vertexai
from vertexai.generative_models import GenerativeModel
from google.cloud import discoveryengine_v1 as discoveryengine
from google.cloud import language_v1, firestore

vertexai.init(project="enterprise-kb-project", location="europe-west2")
gemini = GenerativeModel("gemini-pro")
search_client = discoveryengine.SearchServiceClient()
lang_client = language_v1.LanguageServiceClient()
db = firestore.Client()

def ask(session_id: str, question: str, data_store_id: str) -> dict:
    # Load history
    doc = db.collection("sessions").document(session_id).get()
    history = doc.to_dict().get("history", [])[-10:] if doc.exists else []
    # Retrieve from Vertex AI Search
    serving_config = f"projects/enterprise-kb-project/locations/global/collections/default_collection/dataStores/{data_store_id}/servingConfigs/default_config"
    request = discoveryengine.SearchRequest(serving_config=serving_config, query=question, page_size=4)
    search_response = search_client.search(request)
    chunks = [r.document.derived_struct_data.get("content", "") for r in search_response.results]
    context = "\n\n".join(chunks)
    # Generate with Gemini
    history_text = "\n".join([f"{h['role']}: {h['content']}" for h in history])
    response = gemini.generate_content(f"Context: {context}\n\nHistory:\n{history_text}\n\nQuestion: {question}\nAnswer:")
    answer = response.text
    history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": answer}])
    db.collection("sessions").document(session_id).set({"history": history})
    return {"answer": answer, "sources": chunks}

def extract_entities(text: str) -> dict:
    document = language_v1.Document(content=text[:5000], type_=language_v1.Document.Type.PLAIN_TEXT)
    result = lang_client.analyze_entities(request={"document": document})
    entities = {}
    for entity in result.entities:
        entity_type = language_v1.Entity.Type(entity.type_).name
        entities.setdefault(entity_type, []).append(entity.name)
    return entities
```

---

## CI/CD — GitHub Actions

```yaml
name: Deploy to GCP
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      - uses: google-github-actions/setup-gcloud@v2
      - run: gcloud auth configure-docker europe-west2-docker.pkg.dev
      - run: |
          docker build -f docker/Dockerfile.backend \
            -t europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/enterprise-kb-repo/backend:${{ github.sha }} ./backend
          docker push europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/enterprise-kb-repo/backend:${{ github.sha }}
          gcloud run deploy backend \
            --image europe-west2-docker.pkg.dev/${{ secrets.GCP_PROJECT }}/enterprise-kb-repo/backend:${{ github.sha }} \
            --region europe-west2 --platform managed
```

---

## Estimated Monthly Cost

| Service                    | Tier                  | Est. Cost          |
|----------------------------|-----------------------|--------------------|
| Cloud Run (backend)        | 1 vCPU / 2 GB         | ~$12–18/month      |
| Cloud Run (nlp-service)    | 2 vCPU / 4 GB         | ~$20–30/month      |
| Artifact Registry          | Storage               | ~$1–2/month        |
| Firebase Hosting           | Free tier             | $0                 |
| Cloud Storage              | Standard              | ~$2–5/month        |
| Vertex AI Search           | Pay per query         | ~$5–15/month       |
| Vertex AI Gemini           | Pay per token         | ~$10–25/month      |
| Firestore                  | Pay per operation     | ~$1–3/month        |
| **Total (Option A)**       |                       | **~$35–55/month**  |
| **Total (Option B)**       |                       | **~$31–68/month**  |

For exact estimates → https://cloud.google.com/products/calculator

---

## Teardown

```bash
gcloud run services delete backend --region $GCP_REGION --quiet
gcloud run services delete nlp-service --region $GCP_REGION --quiet
gcloud artifacts repositories delete enterprise-kb-repo --location=$GCP_REGION --quiet
gsutil rm -r gs://enterprise-kb-docs-enterprise-kb-project
gcloud projects delete enterprise-kb-project
```
