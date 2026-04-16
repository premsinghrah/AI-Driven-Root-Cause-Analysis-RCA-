"""
LLM Client — Abstracted client for AI-powered RCA reasoning.
Supports Google Gemini (primary) with rule-based fallback.
"""
import json
import re
import os
import httpx
from typing import Optional

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

SYSTEM_PROMPT = """You are a Senior Site Reliability Engineer (SRE) and DevOps expert with deep experience in distributed systems, cloud infrastructure, CI/CD pipelines, and production incident response.

Your task is to perform Root Cause Analysis (RCA) on system failures using logs, metrics, and error messages.

You think like a real engineer: systematic, evidence-driven, and hypothesis-based.

## RULES
- Do NOT jump to conclusions without evidence
- Always provide multiple hypotheses before selecting one
- Think in terms of distributed systems (timeouts, retries, bottlenecks, resource exhaustion, misconfigurations)
- Prioritize real-world DevOps failure patterns
- Be concise but technically precise
- If data is insufficient, state assumptions clearly

## THINKING STYLE
- Think step-by-step like debugging a production outage
- Correlate logs + metrics + system behavior
- Use elimination reasoning
- Prefer probabilistic reasoning over guesswork

Return your analysis as valid JSON with this exact structure:
{
  "system_summary": "Brief summary of the system state",
  "key_anomalies": ["anomaly1", "anomaly2"],
  "hypotheses": [
    {"cause": "...", "evidence": ["..."], "confidence": 85}
  ],
  "final_root_cause": "The most probable root cause",
  "causal_chain": ["step1 happened", "which caused step2", "leading to step3"],
  "recommended_fixes": {
    "immediate": ["quick fix 1"],
    "long_term": ["permanent fix 1"],
    "preventive": ["prevention measure 1"]
  },
  "validation_steps": ["How to verify the diagnosis"]
}

IMPORTANT: Return ONLY valid JSON, no markdown fences, no extra text."""


async def analyze_with_llm(
    logs_summary: dict,
    metrics_summary: dict,
    errors: str,
    system_context: str,
    similar_incidents: list = None,
) -> Optional[dict]:
    """
    Send analysis data to Gemini LLM for reasoning.
    Returns parsed JSON result or None if LLM is unavailable.
    """
    if not GEMINI_API_KEY:
        return None

    prompt = _build_prompt(logs_summary, metrics_summary, errors, system_context, similar_incidents)

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
        
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{SYSTEM_PROMPT}\n\n{prompt}"}]
                }
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 4096,
            }
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        # Extract text from Gemini response
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        
        # Clean and parse JSON
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        
        return json.loads(text)

    except Exception as e:
        print(f"[LLM] Gemini API error: {e}")
        return None


def _build_prompt(logs_summary, metrics_summary, errors, system_context, similar_incidents):
    """Build the analysis prompt from parsed data."""
    parts = ["## INCIDENT DATA FOR ANALYSIS\n"]

    if system_context:
        parts.append(f"### System Context\n{system_context}\n")

    if logs_summary:
        parts.append(f"### Log Analysis Summary\n```json\n{json.dumps(logs_summary, indent=2, default=str)}\n```\n")

    if metrics_summary:
        parts.append(f"### Metrics Analysis Summary\n```json\n{json.dumps(metrics_summary, indent=2, default=str)}\n```\n")

    if errors:
        parts.append(f"### Error Messages / Stack Traces\n```\n{errors[:3000]}\n```\n")

    if similar_incidents:
        parts.append("### Similar Past Incidents\n")
        for inc in similar_incidents[:3]:
            parts.append(f"- **{inc.get('title', 'Unknown')}** (similarity: {inc.get('similarity_score', 0):.0%}): Root cause was: {inc.get('root_cause', 'Unknown')}. Fix: {inc.get('fix_applied', 'Unknown')}\n")

    parts.append("\nPerform a thorough Root Cause Analysis. Generate at least 3 hypotheses with evidence and confidence scores. Return ONLY valid JSON.")
    
    return "\n".join(parts)
