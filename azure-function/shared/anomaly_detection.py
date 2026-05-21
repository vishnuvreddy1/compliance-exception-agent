import os
from typing import Any

import requests


def run_anomaly_detection(payload: dict[str, Any], validation_result: dict[str, Any]) -> dict[str, Any]:
    endpoint = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]
    api_key = os.environ["AZURE_OPENAI_API_KEY"]
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")

    url = f"{endpoint}/openai/deployments/{deployment}/chat/completions"
    params = {"api-version": api_version}
    headers = {"api-key": api_key, "Content-Type": "application/json"}

    body = {
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a compliance document anomaly detector. Return only JSON with "
                    "riskLevel, anomalies, recommendedAction, and summary."
                ),
            },
            {
                "role": "user",
                "content": _build_prompt(payload, validation_result),
            },
        ],
    }

    response = requests.post(url, params=params, headers=headers, json=body, timeout=30)
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    return response.json() if not content else __import__("json").loads(content)


def _build_prompt(payload: dict[str, Any], validation_result: dict[str, Any]) -> str:
    return (
        "Review this extracted document payload and deterministic validation result.\n\n"
        "Extracted payload:\n"
        f"{payload}\n\n"
        "Validation result:\n"
        f"{validation_result}\n\n"
        "Look for suspicious values, missing context, unusual vendor/payment/date patterns, "
        "and classification concerns."
    )
