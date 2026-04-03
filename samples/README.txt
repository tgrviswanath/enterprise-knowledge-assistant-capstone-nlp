Sample files:
  ai_knowledge_base.txt  - 10-paragraph AI/ML knowledge document (ingest this first)
  rag_questions.txt      - 10 questions grounded in the knowledge base
  service_agreement.txt  - Contract document for NER + summarization testing
                           (copy from project-21 samples or use the one here)

Usage workflow:
  Step 1 - Ingest documents:
    Upload ai_knowledge_base.txt via the Ingest tab
    Upload service_agreement.txt (from project-21/samples) for variety

  Step 2 - Semantic Search:
    Search for: "neural networks"
    Search for: "retrieval augmented generation"
    Search for: "fine-tuning methods"

  Step 3 - RAG Q&A:
    Ask each question from rag_questions.txt
    Verify answers cite the correct source chunks

  Step 4 - NER:
    Paste the service_agreement.txt content into the NER tab
    Expected entities: PERSON, ORG, DATE, MONEY, GPE

  Step 5 - Summarization:
    Upload ai_knowledge_base.txt to the Summarize tab
    Expected: 2-3 sentence summary covering AI, ML, NLP, LLMs, RAG

Memory test:
  Ask "What is RAG?" then follow up with "How does it reduce hallucinations?"
  The system should remember the RAG context from the previous turn.
