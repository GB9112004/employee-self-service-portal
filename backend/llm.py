import json
import os
from google import genai
from rag import retrieve_policy_chunks


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")
    return genai.Client(api_key=api_key)


def answer_hr_question(question: str) -> dict:
    chunks = retrieve_policy_chunks(question, top_k=4)
    context_blocks = "\n\n".join(
        f"[Page {c['page']} | {c['source']}]: {c['text']}" for c in chunks
    )

    prompt = f"""You are an HR policy assistant. Answer the employee's question using ONLY the policy excerpts below.
Include exact page citations like (Page 1). If the excerpts do not contain the answer, say you don't know.

Policy excerpts:
{context_blocks}

Question: {question}
"""
    client = _get_client()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    citations = sorted({c["page"] for c in chunks if c.get("page") is not None})
    return {
        "answer": response.text,
        "citations": citations,
        "source": "hr_policy.pdf",
    }


def draft_jira_ticket(
    employee: dict, request_text: str, issue_type: str = "Task"
) -> dict:
    prompt = f"""Draft a concise Jira ticket as JSON with keys "summary" and "description".
Employee: {employee["full_name"]} ({employee["employee_code"]}, {employee["department"]}, {employee["email"]})
Manager: {employee["reporting_manager_name"]} ({employee["reporting_manager_email"]})
Issue Type: {issue_type}
Request: {request_text}
"""
    client = _get_client()
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    data = json.loads(response.text)
    return {
        "summary": data.get("summary", request_text[:80]),
        "description": data.get("description", request_text),
        "issue_type": issue_type,
    }
