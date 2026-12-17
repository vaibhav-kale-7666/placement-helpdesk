# 🎓 AI Placement Helpdesk

**Live demo:** _paste your Streamlit link here_

An AI agent that answers college placement questions from real placement documents (RAG) and checks a student's eligibility with a tool.

## Problem
Placement rules, company criteria and selection processes are scattered across PDFs and notices. Students keep asking the same questions to the placement cell.

## How it works
```
Student -> Streamlit UI -> Gemini (function calling)
                             |-> search_placement_docs -> ChromaDB (placement documents)
                             |-> check_eligibility     -> data/companies.csv
```
The agent decides by itself which tool to call. The UI shows the tool used under every answer.

## Run locally (VS Code)
```bash
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # Mac/Linux: cp .env.example .env   -> then put your key in .env
python ingest.py                  # builds the vector DB from data/docs
streamlit run app.py
```
Get a free Gemini API key at https://aistudio.google.com

## Evaluation
22 questions in `eval_set.json` (rules, preparation, eligibility, and one out-of-scope question to test hallucination).
```bash
python eval.py v1
python eval.py v2
python eval.py v3
```
Each run appends a row to `results.csv`. Versions are defined in `agent.py`.

| Version | Change | Accuracy |
|---|---|---|
| v1 | Basic prompt, top_k = 2 | _fill from results.csv_ |
| v2 | Strict system prompt (answer only from documents), top_k = 3 | _fill_ |
| v3 | v2 + short format, top_k = 5 | _fill_ |

## Design choices and trade-offs
- **Gemini 2.5 Flash:** free tier, supports function calling, fast.
- **ChromaDB:** runs locally, no server, easy to deploy.
- **Paragraph chunks (max 800 chars, 100 overlap for long ones):** keeps one company or one rule together, so retrieval returns complete answers.
- **CSV + tool for eligibility, RAG for documents:** eligibility needs exact numeric comparison, an LLM reading text can get it wrong. A tool is deterministic.
- **Hallucination control:** temperature 0, the prompt says answer only from retrieved text, otherwise say "I don't know". One eval question tests this.
- **Limitation:** answers are only as good as the documents. Single-college, text-only.

## Deploy on Streamlit Community Cloud
1. Push this repo to GitHub (public).
2. https://share.streamlit.io -> New app -> select repo, branch `main`, file `app.py`.
3. Advanced settings -> Python 3.11, and Secrets:
   ```toml
   GEMINI_API_KEY = "your_key"
   ```
4. Deploy. The vector DB is built automatically on first start.

## Using your own college data
- Put PDFs or .txt files in `data/docs/` (delete the sample files), then run `python ingest.py`.
- Update `data/companies.csv` with real criteria.
- Rewrite `eval_set.json` questions from your own documents.

> The data included in this repo is **sample data** for a fictional college.
