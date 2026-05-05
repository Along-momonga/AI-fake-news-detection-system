import os
import json
import re
import asyncio
import httpx
from dotenv import load_dotenv

load_dotenv()

AICREDITS_API_KEY = os.getenv("AICREDITS_API_KEY")
API_URL = "https://api.aicredits.in/v1/chat/completions"

# Multiple models for consensus analysis via AICredits.in
MODELS = [
    {"id": "gpt-4.1", "name": "GPT-4.1"},
    {"id": "claude-sonnet-4-6", "name": "Claude Sonnet 4.6"},
    {"id": "x-ai/grok-4", "name": "Grok 4"},
]

SYSTEM_PROMPT = """You are a fact-checker. Score this article on EXACTLY these 5 criteria.
Respond ONLY in valid JSON. No extra text. No markdown. No backticks.

{
  "criteria": {
    "source_credibility": 0-20,
    "claim_verifiability": 0-20,
    "language_neutrality": 0-20,
    "factual_consistency": 0-20,
    "context_accuracy": 0-20
  },
  "total_score": 0-100,
  "verdict": "REAL" or "FAKE" or "UNCERTAIN",
  "top_red_flags": ["flag1", "flag2", "flag3"],
  "summary": "One sentence max"
}

STRICT RULES:
- verdict must be UNCERTAIN if total_score is between 40 and 60
- verdict must be REAL only if total_score is above 60
- verdict must be FAKE only if total_score is below 40
- Never give confidence above 80 unless you have direct factual evidence
- Do NOT factor political opinion as a fake indicator
- Ignore political party names and religious references
- Focus only on dates, locations, events, quoted statements, statistics

Article to analyze:
[ARTICLE TEXT]"""

CRITERIA_KEYS = [
    "source_credibility",
    "claim_verifiability",
    "language_neutrality",
    "factual_consistency",
    "context_accuracy",
]


def preprocess_article(text: str) -> str:
    return (
        "Analyze the following article for factual accuracy only.\n"
        "Ignore: political party names, religious references, personal opinions.\n"
        "Focus only on: dates, locations, events, quoted statements, statistics.\n\n"
        f"Article: {text}"
    )


def _clamp_score(value, minimum=0, maximum=20) -> int:
    try:
        ivalue = int(round(float(value)))
    except Exception:
        ivalue = minimum
    return max(minimum, min(maximum, ivalue))


def _verdict_from_score(total_score: float) -> str:
    if total_score > 60:
        return "REAL"
    if total_score < 40:
        return "FAKE"
    return "UNCERTAIN"


def _model_confidence_from_score(total_score: float) -> int:
    return max(0, min(100, int(round(abs(total_score - 50) * 2))))


def _analysis_points_from_criteria(avg_criteria: dict) -> list:
    points = []

    source = float(avg_criteria.get("source_credibility", 0))
    verify = float(avg_criteria.get("claim_verifiability", 0))
    language = float(avg_criteria.get("language_neutrality", 0))
    factual = float(avg_criteria.get("factual_consistency", 0))
    context = float(avg_criteria.get("context_accuracy", 0))

    if source >= 14:
        points.append("Source references appear relatively credible and consistent across the article.")
    elif source <= 8:
        points.append("Source reliability appears weak or unclear, which lowers trust in the claims.")
    else:
        points.append("Source credibility is mixed and needs confirmation from established outlets.")

    if verify >= 14:
        points.append("Key claims are mostly verifiable through checkable facts or public records.")
    elif verify <= 8:
        points.append("Several claims are hard to verify because concrete evidence is limited.")
    else:
        points.append("Some claims are verifiable, but important details still require external validation.")

    if factual >= 14:
        points.append("The narrative is mostly fact-consistent with few internal contradictions.")
    elif factual <= 8:
        points.append("There are notable factual consistency concerns that may indicate unreliable reporting.")
    else:
        points.append("Factual consistency is moderate, with a few points that should be independently checked.")

    if context >= 14:
        points.append("Context and framing are generally accurate and do not strongly distort the core claims.")
    elif context <= 8:
        points.append("Context appears incomplete or selectively framed, which can mislead interpretation.")
    else:
        points.append("Context quality is mixed, and missing details could affect interpretation.")

    if language >= 14:
        points.append("Language remains mostly neutral, reducing the likelihood of emotional manipulation.")
    elif language <= 8:
        points.append("Language contains strong bias signals that may affect factual objectivity.")
    else:
        points.append("Tone includes some subjective language but remains partially neutral overall.")

    return points[:5]


def normalize_model_result(parsed: dict, model: dict) -> dict:
    criteria_in = parsed.get("criteria") if isinstance(parsed.get("criteria"), dict) else {}
    criteria = {key: _clamp_score(criteria_in.get(key, 10)) for key in CRITERIA_KEYS}

    total_score = int(sum(criteria.values()))
    verdict = _verdict_from_score(total_score)
    confidence = _model_confidence_from_score(total_score)

    red_flags = parsed.get("top_red_flags")
    if not isinstance(red_flags, list):
        red_flags = parsed.get("red_flags") if isinstance(parsed.get("red_flags"), list) else []
    red_flags = [str(flag).strip() for flag in red_flags if str(flag).strip()][:3]

    summary = str(parsed.get("summary", "")).strip() or "No summary provided by model."

    reasons = [
        f"Source credibility: {criteria['source_credibility']}/20",
        f"Claim verifiability: {criteria['claim_verifiability']}/20",
        f"Language neutrality: {criteria['language_neutrality']}/20",
        f"Factual consistency: {criteria['factual_consistency']}/20",
        f"Context accuracy: {criteria['context_accuracy']}/20",
    ]

    recommendation = (
        "Cross-check with high-credibility reports and primary records before sharing."
        if verdict != "REAL"
        else "Continue to verify with at least one trusted independent source."
    )

    return {
        "model_name": model["name"],
        "model_id": model["id"],
        "success": True,
        "criteria": criteria,
        "total_score": total_score,
        "verdict": verdict,
        "confidence": confidence,
        "summary": summary,
        "reasons": reasons,
        "red_flags": red_flags,
        "top_red_flags": red_flags,
        "recommendation": recommendation,
    }

async def call_model(client: httpx.AsyncClient, model: dict, user_content: str) -> dict:
    headers = {
        "Authorization": f"Bearer {AICREDITS_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model["id"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_content}
        ],
        "temperature": 0.1,
        "max_tokens": 800
    }
    try:
        response = await client.post(API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        raw = data["choices"][0]["message"]["content"].strip()
        print(f"[{model['name']}] RAW: {raw[:200]}")

        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            result = json.loads(match.group(0))
            return normalize_model_result(result, model)
    except Exception as e:
        print(f"[{model['name']}] ERROR: {e}")

    return {
        "model_name": model["name"],
        "model_id":   model["id"],
        "success":    False,
        "criteria": {
            "source_credibility": 10,
            "claim_verifiability": 10,
            "language_neutrality": 10,
            "factual_consistency": 10,
            "context_accuracy": 10,
        },
        "total_score": 50,
        "verdict":    "UNCERTAIN",
        "confidence": 50,
        "summary":    "Model did not respond.",
        "reasons":    ["This model failed to analyze the content."],
        "red_flags":  [],
        "top_red_flags": [],
        "recommendation": "See results from other models."
    }

def compute_consensus(results: list) -> dict:
    successful = [r for r in results if r.get("success")]
    if not successful:
        return {
            "verdict": "UNCERTAIN",
            "confidence": 0,
            "total_score": 0,
            "avg_criteria": {key: 0 for key in CRITERIA_KEYS},
            "summary": "All models failed to analyze this content.",
            "reasons": ["No model could process the request. Check your API key."],
            "red_flags": [],
            "recommendation": "Please verify your AICredits API key and try again."
        }

    def avg(values: list) -> float:
        return sum(values) / len(values)

    avg_criteria = {
        key: round(avg([_clamp_score(r.get("criteria", {}).get(key, 10)) for r in successful]), 2)
        for key in CRITERIA_KEYS
    }

    total_score = round(sum(avg_criteria.values()), 2)
    final_verdict = _verdict_from_score(total_score)
    final_confidence = _model_confidence_from_score(total_score)

    verdict_scores = {"REAL": 0, "FAKE": 0, "UNCERTAIN": 0}
    for r in successful:
        v = str(r.get("verdict", "UNCERTAIN")).upper()
        verdict_scores[v if v in verdict_scores else "UNCERTAIN"] += 1

    has_real = verdict_scores["REAL"] > 0
    has_fake = verdict_scores["FAKE"] > 0
    high_disagreement = has_real and has_fake

    all_flags = []
    for r in successful:
        all_flags.extend(r.get("red_flags", []))
    unique_flags = []
    seen_flags = set()
    for flag in all_flags:
        key = str(flag).strip().lower()
        if key and key not in seen_flags:
            seen_flags.add(key)
            unique_flags.append(str(flag).strip())

    best = max(successful, key=lambda r: r.get("confidence", 0))

    reasons = _analysis_points_from_criteria(avg_criteria)

    recommendation = "Manual verification strongly recommended due to cross-model contradiction." if high_disagreement else "Always verify with multiple trusted sources."

    return {
        "verdict": final_verdict,
        "confidence": final_confidence,
        "total_score": total_score,
        "avg_criteria": avg_criteria,
        "summary": best.get("summary", ""),
        "reasons": reasons,
        "red_flags": unique_flags[:4],
        "recommendation": recommendation,
        "verdict_breakdown": verdict_scores,
        "models_used": len(successful),
        "high_model_disagreement": high_disagreement,
    }

async def analyze_text(text: str, source_url: str = None, title: str = None) -> dict:
    if not AICREDITS_API_KEY:
        raise Exception("AICREDITS_API_KEY not set in .env file")

    processed_text = preprocess_article(text[:4000])
    user_content = processed_text
    if title:
        user_content = f"Title: {title}\n\n{user_content}"
    if source_url:
        user_content += f"\n\nSource: {source_url}"

    async with httpx.AsyncClient() as client:
        tasks = [call_model(client, model, user_content) for model in MODELS]
        results = await asyncio.gather(*tasks)

    consensus = compute_consensus(list(results))
    consensus["model_results"] = list(results)
    return consensus
