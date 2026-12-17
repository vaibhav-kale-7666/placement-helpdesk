"""Agent: Gemini + 2 tools (RAG search over documents, eligibility check)."""
import csv
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

import db
from embed import embed
load_dotenv()

MODEL = "gemini-3.5-flash-lite"

STRICT = (
    "You are the placement helpdesk assistant of a college. Rules: "
    "1) For questions about selection process, preparation topics, packages, rules, documents or dates, "
    "ALWAYS call search_placement_docs first and answer ONLY from the returned text. "
    "2) For eligibility questions, ALWAYS call check_eligibility with the student's CGPA, backlogs, company "
    "and branch (if given). If CGPA, backlogs or company is missing, ask the student for it. "
    "3) If the answer is not in the documents, say exactly: I don't know, this is not in the placement documents. "
    "4) Never invent numbers, dates or company details."
)
FORMAT = " Keep the answer short (max 5 lines). Use bullet points for lists."

# Each version = one experiment. Run: python eval.py v1 / v2 / v3
VERSIONS = {
    "v1": {"top_k": 2, "prompt": "You are a placement assistant. Use the tools to answer student questions."},
    "v2": {"top_k": 3, "prompt": STRICT},
    "v3": {"top_k": 5, "prompt": STRICT + FORMAT},
}
DEFAULT_VERSION = "v3"


def _make_search_tool(top_k):
    def search_placement_docs(query: str) -> str:
        """Search the college placement documents and return the most relevant passages."""
        col = db.get_client().get_collection("placement")
        result = col.query(query_embeddings=embed([query], "RETRIEVAL_QUERY"), n_results=top_k)
        return "\n---\n".join(result["documents"][0])

    return search_placement_docs


def check_eligibility(cgpa: float, backlogs: int, company: str, branch: str = "") -> str:
    """Check if a student is eligible for a company using CGPA, active backlogs and (optionally) branch.
    branch is a short code such as CS, IT, ENTC, MECH, CIVIL, ELECTRICAL."""
    with open("data/companies.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["company"].lower() != company.strip().lower():
                continue
            reasons = []
            if cgpa < float(row["min_cgpa"]):
                reasons.append(f"CGPA {cgpa} is below the required {row['min_cgpa']}")
            if backlogs > int(row["max_backlogs"]):
                reasons.append(f"{backlogs} backlogs exceed the allowed {row['max_backlogs']}")
            allowed = [b.strip().upper() for b in row["branches"].split(";")]
            if row["branches"].upper() != "ALL":
                if branch and branch.strip().upper() not in allowed:
                    reasons.append(f"branch {branch} is not allowed (allowed: {row['branches']})")
            if reasons:
                return f"Not eligible for {row['company']}: " + "; ".join(reasons) + "."
            note = ""
            if row["branches"].upper() != "ALL" and not branch:
                note = f" Note: only these branches are allowed: {row['branches']}."
            return f"Eligible for {row['company']}.{note}"
    return f"No criteria found for {company}."


def _tools_used(response):
    names = []
    for content in (getattr(response, "automatic_function_calling_history", None) or []):
        for part in (content.parts or []):
            if part.function_call:
                names.append(part.function_call.name)
    return names


def ask(question, version=DEFAULT_VERSION, history=None):
    """Returns (answer_text, list_of_tools_used). history = [{"role": "user"/"assistant", "text": ...}]"""
    cfg = VERSIONS[version]
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    contents = [
        types.Content(role="user" if h["role"] == "user" else "model", parts=[types.Part(text=h["text"])])
        for h in (history or [])
    ]
    contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
    config = types.GenerateContentConfig(
        system_instruction=cfg["prompt"],
        tools=[_make_search_tool(cfg["top_k"]), check_eligibility],  # automatic function calling
        temperature=0,
    )
    last_error = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(model=MODEL, contents=contents, config=config)
            return (response.text or ""), _tools_used(response)
        except Exception as e:  # rate limit / network
            last_error = e
            time.sleep(5 * (attempt + 1))
    raise last_error
