"""LLM calls, made only to Amazon Bedrock."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

from config import AWS_REGION, BEDROCK_MODEL_ID
from core.guardrails import redact_pii

logger = logging.getLogger("arthsetu.llm")

BEDROCK_PAUSE_SECONDS = 600
_BEDROCK_REFUSALS = {"AccessDeniedException", "ResourceNotFoundException", "NoCredentialsError"}

_bedrock: Any = None
_bedrock_retry_at = 0.0


def format_user_persona(profile: dict[str, Any]) -> str:
    """Format user profile details into a readable string for the LLM prompt."""
    if not profile:
        return "User Persona: Not available."

    details = []
    if profile.get("occupation"):
        details.append(f"- Occupation/Job: {profile['occupation']}")
    if profile.get("monthly_income_inr") is not None:
        details.append(f"- Monthly Income: Rs. {profile['monthly_income_inr']}")
    if profile.get("monthly_expenses_inr") is not None:
        details.append(f"- Monthly Expenses: Rs. {profile['monthly_expenses_inr']}")
    if profile.get("monthly_debt_emi_inr") is not None:
        details.append(f"- Monthly Debt EMI: Rs. {profile['monthly_debt_emi_inr']}")
    if profile.get("emergency_fund_inr") is not None:
        details.append(f"- Emergency Fund: Rs. {profile['emergency_fund_inr']}")
    if profile.get("savings_rate_pct") is not None:
        details.append(f"- Savings Rate: {profile['savings_rate_pct']}%")

    # Financial indicators
    indicators = []
    if profile.get("has_bank_account") is not None:
        indicators.append(f"Has bank account: {profile['has_bank_account']}")
    if profile.get("has_informal_debt") is not None:
        indicators.append(f"Has informal debt: {profile['has_informal_debt']}")
    if profile.get("land_ownership") is not None:
        indicators.append(f"Owns land: {profile['land_ownership']}")
    if profile.get("has_disability") is not None:
        indicators.append(f"Has disability: {profile['has_disability']}")
    if profile.get("has_daughter_below_10") is not None:
        indicators.append(f"Has daughter below 10: {profile['has_daughter_below_10']}")
    if profile.get("has_child") is not None:
        indicators.append(f"Has child: {profile['has_child']}")
    if profile.get("not_epf_member") is not None:
        indicators.append(f"Not an EPF member: {profile['not_epf_member']}")
    if profile.get("age") is not None:
        indicators.append(f"Age: {profile['age']}")

    if indicators:
        details.append("- Additional Indicators:\n    " + "\n    ".join(indicators))

    return "User Persona & Financial Situation:\n" + "\n".join(details)


def llm_available() -> bool:
    """Return True if a Bedrock model is configured."""
    return bool(BEDROCK_MODEL_ID)


def call_llm(
    prompt: str,
    system_prompt: str | None = None,
    response_format: str = "text",
    model: str | None = None,
) -> str | None:
    """Ask Amazon Bedrock. Return None if it is unset or does not answer, so agents use local rules.

    ``model`` is accepted for compatibility. The model is set by BEDROCK_MODEL_ID.
    """
    if BEDROCK_MODEL_ID and time.monotonic() >= _bedrock_retry_at:
        try:
            # Every LLM call passes through here, so nothing can reach the model unmasked.
            return _call_bedrock(redact_pii(prompt), redact_pii(system_prompt or ""), response_format)
        except Exception as exc:
            _pause_bedrock_if_refused(exc)
            logger.error("Bedrock call failed: %s", exc)

    return None


def _bedrock_client() -> Any:
    """Create the Bedrock client once. Credentials come from the EC2 instance role."""
    global _bedrock
    if _bedrock is None:
        import boto3
        from botocore.config import Config

        _bedrock = boto3.client(
            "bedrock-runtime",
            region_name=AWS_REGION,
            config=Config(connect_timeout=3, read_timeout=20, retries={"max_attempts": 2, "mode": "standard"}),
        )
    return _bedrock


def _call_bedrock(prompt: str, system_prompt: str, response_format: str) -> str:
    """Call the configured Bedrock model through the Converse API."""
    system = [system_prompt] if system_prompt else []
    if response_format == "json":
        system.append("Return one valid JSON object and nothing else.")

    request: dict[str, Any] = {
        "modelId": BEDROCK_MODEL_ID,
        "messages": [{"role": "user", "content": [{"text": prompt or " "}]}],
        "inferenceConfig": {"maxTokens": 1500, "temperature": 0.2},
    }
    if system:
        request["system"] = [{"text": text} for text in system]

    content = _bedrock_client().converse(**request)["output"]["message"]["content"]
    text = "".join(block.get("text", "") for block in content).strip()
    if response_format == "json" and "{" in text:
        text = text[text.index("{"):text.rindex("}") + 1]
    if not text:
        raise ValueError("Bedrock returned no text")
    return text


def _pause_bedrock_if_refused(exc: Exception) -> None:
    """Skip Bedrock for a while when AWS refuses access, so each message isn't slowed down."""
    global _bedrock_retry_at
    code = getattr(exc, "response", {}).get("Error", {}).get("Code", type(exc).__name__)
    # An account without Bedrock access gets a ValidationException saying "Operation not allowed".
    if code in _BEDROCK_REFUSALS or "Operation not allowed" in str(exc):
        _bedrock_retry_at = time.monotonic() + BEDROCK_PAUSE_SECONDS
        logger.warning("Bedrock refused access (%s). Trying again in %d minutes.", code, BEDROCK_PAUSE_SECONDS // 60)


def extract_profile_from_text(text: str) -> dict[str, Any]:
    """Extract user profile fields mentioned in a plain-language message.

    Uses a fast LLM call to pull structured financial details (income,
    expenses, occupation, age, etc.) that the user states conversationally.
    Returns only the keys that were actually found — never overwrites with
    None / 0 values for things the user did not mention.
    """
    system_prompt = """You are a profile extraction assistant for ArthSetu, an Indian financial guidance app.
Read the user message carefully and extract ONLY financial/personal details that are explicitly mentioned.

Extract these fields if present:
- occupation (string: their job/work type, e.g. "content_creator", "farmer", "gig_worker", "salaried", "daily_wage", "self_employed", "street_vendor")
- monthly_income_inr (number in rupees — convert "30k" → 30000, "1 lakh" → 100000)
- monthly_expenses_inr (number in rupees)
- monthly_debt_emi_inr (number in rupees)
- emergency_fund_inr (number in rupees)
- age (integer)
- has_bank_account (boolean)
- has_informal_debt (boolean)
- land_ownership (boolean)
- savings_rate_pct (number 0-100)

Rules:
- ONLY include fields that are clearly mentioned. Do NOT guess or infer.
- Return an empty JSON object {{}} if nothing is mentioned.
- Return only valid JSON with the extracted keys and their values.
- Do not include keys with null/None values.
"""
    try:
        response_text = call_llm(
            prompt=text,
            system_prompt=system_prompt,
            response_format="json",
        )
        if not response_text:
            return {}
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(
                l for i, l in enumerate(lines)
                if not (i == 0 and l.startswith("```")) and not (i == len(lines) - 1 and l.startswith("```"))
            ).strip()
        extracted = json.loads(cleaned)
        # Safety: strip any null/zero/empty values that shouldn't overwrite existing data
        return {k: v for k, v in extracted.items() if v is not None and v != "" and v != 0}
    except Exception as e:
        logger.warning(f"Profile extraction failed (non-critical): {e}")
        return {}

