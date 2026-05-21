import os
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


DOCUMENT_TYPES = {"invoice", "contract", "compliance_form"}

REQUIRED_FIELDS = {
    "invoice": ["vendorName", "invoiceNumber", "invoiceDate", "totalAmount"],
    "contract": ["vendorName", "contractId", "effectiveDate", "expirationDate"],
    "compliance_form": ["vendorName", "formType", "certificationDate", "authorizedSigner"],
}


def validate_document(payload: dict[str, Any]) -> dict[str, Any]:
    document_type = str(payload.get("documentType", "")).strip().lower()
    fields = payload.get("extractedFields") or {}
    exceptions: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    if document_type not in DOCUMENT_TYPES:
        exceptions.append(_issue("document.type", "high", f"Unsupported document type: {document_type or 'missing'}."))
    else:
        _validate_required_fields(document_type, fields, exceptions)

    _validate_confidence(payload, exceptions, warnings)
    _validate_vendor(fields, warnings)

    if document_type == "invoice":
        _validate_invoice(fields, exceptions, warnings)
    elif document_type == "contract":
        _validate_contract(fields, exceptions)
    elif document_type == "compliance_form":
        _validate_compliance_form(fields, exceptions, warnings)

    status = "ReadyForDataverse" if not exceptions else "Exception"

    return {
        "documentId": payload.get("documentId"),
        "documentType": document_type,
        "isValid": not exceptions,
        "status": status,
        "exceptions": exceptions,
        "warnings": warnings,
        "normalizedFields": _normalize_fields(document_type, fields),
    }


def _validate_required_fields(document_type: str, fields: dict[str, Any], exceptions: list[dict[str, str]]) -> None:
    for field_name in REQUIRED_FIELDS[document_type]:
        if _is_blank(fields.get(field_name)):
            exceptions.append(_issue("required.field", "high", f"Missing required field: {field_name}."))


def _validate_confidence(
    payload: dict[str, Any],
    exceptions: list[dict[str, str]],
    warnings: list[dict[str, str]],
) -> None:
    min_confidence = _decimal(os.getenv("MIN_CONFIDENCE", "0.85"))
    confidence = _decimal(payload.get("confidence"))

    if confidence is None:
        warnings.append(_issue("confidence.missing", "medium", "Document extraction confidence was not provided."))
        return

    if min_confidence is not None and confidence < min_confidence:
        exceptions.append(
            _issue(
                "confidence.threshold",
                "high",
                f"Extraction confidence {confidence} is below threshold {min_confidence}.",
            )
        )


def _validate_vendor(fields: dict[str, Any], warnings: list[dict[str, str]]) -> None:
    approved_vendors = [vendor.strip().lower() for vendor in os.getenv("APPROVED_VENDORS", "").split(",") if vendor.strip()]
    vendor_name = str(fields.get("vendorName", "")).strip().lower()

    if approved_vendors and vendor_name and vendor_name not in approved_vendors:
        warnings.append(_issue("vendor.approval", "medium", "Vendor is not in the approved vendor list."))


def _validate_invoice(
    fields: dict[str, Any],
    exceptions: list[dict[str, str]],
    warnings: list[dict[str, str]],
) -> None:
    total_amount = _decimal(fields.get("totalAmount"))
    if total_amount is not None and total_amount <= 0:
        exceptions.append(_issue("invoice.amount", "high", "Invoice total must be greater than zero."))

    invoice_date = _parse_date(fields.get("invoiceDate"))
    due_date = _parse_date(fields.get("dueDate"))

    if invoice_date and invoice_date > date.today():
        exceptions.append(_issue("invoice.date.future", "high", "Invoice date cannot be in the future."))

    if invoice_date and due_date and due_date < invoice_date:
        exceptions.append(_issue("invoice.dueDate", "medium", "Due date cannot be earlier than invoice date."))

    if total_amount is not None and total_amount >= Decimal("10000"):
        warnings.append(_issue("invoice.highValue", "medium", "High-value invoice should be reviewed for compliance routing."))


def _validate_contract(fields: dict[str, Any], exceptions: list[dict[str, str]]) -> None:
    effective_date = _parse_date(fields.get("effectiveDate"))
    expiration_date = _parse_date(fields.get("expirationDate"))

    if effective_date and expiration_date and expiration_date <= effective_date:
        exceptions.append(_issue("contract.dateRange", "high", "Expiration date must be after effective date."))


def _validate_compliance_form(
    fields: dict[str, Any],
    exceptions: list[dict[str, str]],
    warnings: list[dict[str, str]],
) -> None:
    certification_date = _parse_date(fields.get("certificationDate"))
    if certification_date and certification_date > date.today():
        exceptions.append(_issue("compliance.certificationDate", "high", "Certification date cannot be in the future."))

    if fields.get("requiresRenewal") is True and _is_blank(fields.get("renewalDate")):
        warnings.append(_issue("compliance.renewal", "medium", "Renewal date is recommended when renewal is required."))


def _normalize_fields(document_type: str, fields: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(fields)
    if "vendorName" in normalized and normalized["vendorName"] is not None:
        normalized["vendorName"] = str(normalized["vendorName"]).strip()

    if document_type == "invoice" and "totalAmount" in normalized:
        amount = _decimal(normalized["totalAmount"])
        normalized["totalAmount"] = str(amount) if amount is not None else normalized["totalAmount"]

    return normalized


def _issue(rule: str, severity: str, message: str) -> dict[str, str]:
    return {"rule": rule, "severity": severity, "message": message}


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def _decimal(value: Any) -> Decimal | None:
    if _is_blank(value):
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        return None


def _parse_date(value: Any) -> date | None:
    if _is_blank(value):
        return None
    if isinstance(value, date):
        return value

    for date_format in ("%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(value), date_format).date()
        except ValueError:
            pass
    return None
