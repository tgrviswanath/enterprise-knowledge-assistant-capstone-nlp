# AWS Deployment Guide — Project 22 Enterprise Knowledge Assistant (Capstone)

---

## AWS Services for Enterprise Knowledge Assistant

### 1. Ready-to-Use AI (No Model Needed)

| Service                    | What it does                                                                 | When to use                                        |
|----------------------------|------------------------------------------------------------------------------|----------------------------------------------------|
| **Amazon Bedrock KB**      | Managed RAG pipeline — ingest docs, embed, store in OpenSearch, query with Claude | Replace your LangChain + FAISS + Ollama pipeline |
| **Amazon Kendra**          | Enterprise semantic search over all ingested documents                       | Replace your FAISS semantic search                 |
| **Amazon Comprehend**      | NER for PERSON, ORG, DATE, MONEY entities — replace spaCy                   | Replace your spaCy NER pipeline                    |
| **Amazon DynamoDB**        | Persistent multi-turn conversation memory per session                        | Replace your in-memory session store               |

> **Amazon Bedrock Knowledge Bases + Kendra + Comprehend + DynamoDB** together replace your entire FAISS + sentence-transformers + spaCy + Ollama + session store pipeline with fully managed services.

### 2. Host Your Own Stack (Keep Current Architecture)

| Service                    | What it does                                                        | When to use                                           |
|----------------------------|---------------------------------------------------------------------|-------------------------------------------------------|
| **AWS App Runner**         | Run backend container — simplest, no VPC or cluster needed          | Quickest path to production                           |
| **Amazon ECS Fargate**     | Run backend + nlp-service containers in a private VPC               | Best match for your current microservice architecture |
| **Amazon ECR**             | Store your Docker images                                            | Used with App Runner, ECS, or EKS                     |

### 3. Supporting Services

| Service                  | Purpose                                                                   |
|--------------------------|---------------------------------------------------------------------------|
| **Amazon S3**            | Store uploaded PDF/DOCX/TXT documents for the knowledge base              |
| **Amazon OpenSearch**    | Persistent vector store — replace in-memory FAISS                        |
| **Amazon DynamoDB**      | Persistent session memory — replace in-memory session store               |
| **AWS Secrets Manager**  | Store API keys and connection strings instead of .env files               |
| **Amazon CloudWatch**    | Track QA latency, retrieval accuracy, session counts, request volume      |

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  S3 + CloudFront — React Frontend                           │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTPS
┌──────────────────────▼──────────────────────────────────────┐
│  AWS App Runner / ECS Fargate — Backend (FastAPI :8000)     │
└──────────────────────┬──────────────────────────────────────┘
                       │ Internal
        ┌──────────────┴──────────────┐
        │ Option A                    │ Option B
        ▼                             ▼
┌───────────────────┐    ┌────────────────────────────────────┐
│ ECS Fargate       │    │ Amazon Bedrock KB + Kendra         │
│ NLP Service :8001 │    │ + Comprehend + DynamoDB            │
│ FAISS+spaCy       │    │ Full enterprise managed stack      │
│ +Ollama+sessions  │    │                                    │
└───────────────────┘    └────────────────────────────────────┘
```

---

## Prerequisites

```bash
aws configure
AWS_REGION=eu-west-2
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
```

---

## Step 1 — Create ECR and Push Images

```bash
aws ecr create-repository --repository-name enterprise-kb/nlp-service --region $AWS_REGION
aws ecr create-repository --repository-name enterprise-kb/backend --region $AWS_REGION
ECR=$AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR
docker build -f docker/Dockerfile.nlp-service -t $ECR/enterprise-kb/nlp-service:latest ./nlp-service
docker push $ECR/enterprise-kb/nlp-service:latest
docker build -f docker/Dockerfile.backend -t $ECR/enterprise-kb/backend:latest ./backend
docker push $ECR/enterprise-kb/backend:latest
```

---

## Step 2 — Create S3 Bucket and DynamoDB Table

```bash
aws s3 mb s3://enterprise-kb-docs-$AWS_ACCOUNT --region $AWS_REGION

aws dynamodb create-table \
  --table-name enterprise-kb-sessions \
  --attribute-definitions AttributeName=session_id,AttributeType=S \
  --key-schema AttributeName=session_id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region $AWS_REGION
```

---

## Step 3 — Deploy with App Runner

```bash
aws apprunner create-service \
  --service-name enterprise-kb-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "'$ECR'/enterprise-kb/backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentVariables": {
          "NLP_SERVICE_URL": "http://nlp-service:8001"
        }
      }
    }
  }' \
  --instance-configuration '{"Cpu": "2 vCPU", "Memory": "4 GB"}' \
  --region $AWS_REGION
```

---

## Option B — Use Amazon Bedrock Knowledge Bases

```python
import boto3, json

bedrock_agent = boto3.client("bedrock-agent-runtime", region_name="eu-west-2")
comprehend = boto3.client("comprehend", region_name="eu-west-2")
dynamodb = boto3.resource("dynamodb", region_name="eu-west-2")
table = dynamodb.Table("enterprise-kb-sessions")

def ask(session_id: str, question: str, kb_id: str) -> dict:
    # Load history
    item = table.get_item(Key={"session_id": session_id}).get("Item", {})
    history = item.get("history", [])[-10:]
    # RAG Q&A
    response = bedrock_agent.retrieve_and_generate(
        input={"text": question},
        retrieveAndGenerateConfiguration={
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": kb_id,
                "modelArn": "arn:aws:bedrock:eu-west-2::foundation-model/anthropic.claude-v2"
            }
        }
    )
    answer = response["output"]["text"]
    citations = [c["retrievedReferences"] for c in response.get("citations", [])]
    # Save history
    history.extend([{"role": "user", "content": question}, {"role": "assistant", "content": answer}])
    table.put_item(Item={"session_id": session_id, "history": history})
    return {"answer": answer, "citations": citations}

def extract_entities(text: str) -> dict:
    result = comprehend.detect_entities(Text=text[:5000], LanguageCode="en")
    entities = {}
    for entity in result["Entities"]:
        entities.setdefault(entity["Type"], []).append(entity["Text"])
    return entities
```

---

## CI/CD — GitHub Actions

```yaml
name: Deploy to AWS
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: eu-west-2
      - uses: aws-actions/amazon-ecr-login@v2
      - run: |
          docker build -f docker/Dockerfile.backend \
            -t ${{ secrets.ECR_REGISTRY }}/enterprise-kb/backend:${{ github.sha }} ./backend
          docker push ${{ secrets.ECR_REGISTRY }}/enterprise-kb/backend:${{ github.sha }}
```

---

## Estimated Monthly Cost

| Service                    | Tier              | Est. Cost          |
|----------------------------|-------------------|--------------------|
| App Runner (backend)       | 2 vCPU / 4 GB     | ~$30–40/month      |
| App Runner (nlp-service)   | 2 vCPU / 4 GB     | ~$30–40/month      |
| ECR + S3 + CloudFront      | Standard          | ~$3–7/month        |
| DynamoDB                   | On-demand         | ~$1–3/month        |
| Bedrock Knowledge Bases    | Pay per query     | ~$10–20/month      |
| Amazon Comprehend          | Pay per unit      | ~$1–3/month        |
| **Total (Option A)**       |                   | **~$63–87/month**  |
| **Total (Option B)**       |                   | **~$45–73/month**  |

For exact estimates → https://calculator.aws

---

## Teardown

```bash
aws ecr delete-repository --repository-name enterprise-kb/backend --force
aws ecr delete-repository --repository-name enterprise-kb/nlp-service --force
aws s3 rm s3://enterprise-kb-docs-$AWS_ACCOUNT --recursive
aws s3 rb s3://enterprise-kb-docs-$AWS_ACCOUNT
aws dynamodb delete-table --table-name enterprise-kb-sessions --region $AWS_REGION
```
