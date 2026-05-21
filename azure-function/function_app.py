import json
import logging
import os

import azure.functions as func

from shared.anomaly_detection import run_anomaly_detection
from shared.business_rules import validate_document

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


@app.route(route="validate-document", methods=["POST"])
def validate_document_route(req: func.HttpRequest) -> func.HttpResponse:
    try:
        payload = req.get_json()
    except ValueError:
        return _json_response({"isValid": False, "errors": ["Request body must be valid JSON."]}, 400)

    validation_result = validate_document(payload)

    anomaly_result = None
    if _azure_openai_configured():
        try:
            anomaly_result = run_anomaly_detection(payload, validation_result)
            validation_result["anomalyResult"] = anomaly_result
            if anomaly_result.get("riskLevel") in {"high", "critical"}:
                validation_result["isValid"] = False
                validation_result["exceptions"].append(
                    {
                        "rule": "ai.anomaly.risk",
                        "severity": "high",
                        "message": "Azure OpenAI marked the document as high-risk.",
                    }
                )
        except Exception as exc:  # pragma: no cover - defensive boundary around external service
            logging.exception("Azure OpenAI anomaly detection failed.")
            validation_result["warnings"].append(
                {
                    "rule": "ai.anomaly.unavailable",
                    "severity": "medium",
                    "message": f"Anomaly detection was skipped: {exc}",
                }
            )

    return _json_response(validation_result, 200)


def _azure_openai_configured() -> bool:
    return all(
        os.getenv(name)
        for name in ["AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_DEPLOYMENT"]
    )


def _json_response(body: dict, status_code: int) -> func.HttpResponse:
    return func.HttpResponse(
        json.dumps(body, default=str),
        status_code=status_code,
        mimetype="application/json",
    )
