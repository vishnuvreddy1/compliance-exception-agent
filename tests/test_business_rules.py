import sys
import unittest
from unittest.mock import patch
from pathlib import Path

FUNCTION_ROOT = Path(__file__).resolve().parents[1] / "azure-function"
sys.path.insert(0, str(FUNCTION_ROOT))

from shared.business_rules import validate_document


class BusinessRulesTests(unittest.TestCase):
    def test_valid_invoice_passes(self):
        payload = {
            "documentId": "DOC-1",
            "documentType": "invoice",
            "confidence": 0.93,
            "extractedFields": {
                "vendorName": "Contoso Supplies",
                "invoiceNumber": "INV-1",
                "invoiceDate": "2026-05-01",
                "dueDate": "2026-05-31",
                "totalAmount": "1200.00",
            },
        }

        result = validate_document(payload)

        self.assertTrue(result["isValid"])
        self.assertEqual(result["status"], "ReadyForDataverse")

    def test_low_confidence_creates_exception(self):
        payload = {
            "documentId": "DOC-2",
            "documentType": "invoice",
            "confidence": 0.5,
            "extractedFields": {
                "vendorName": "Contoso Supplies",
                "invoiceNumber": "INV-2",
                "invoiceDate": "2026-05-01",
                "totalAmount": "1200.00",
            },
        }

        with patch.dict("os.environ", {"MIN_CONFIDENCE": "0.85"}):
            result = validate_document(payload)

        self.assertFalse(result["isValid"])
        self.assertTrue(any(issue["rule"] == "confidence.threshold" for issue in result["exceptions"]))

    def test_contract_expiration_must_be_after_effective_date(self):
        payload = {
            "documentId": "DOC-3",
            "documentType": "contract",
            "confidence": 0.95,
            "extractedFields": {
                "vendorName": "Fabrikam Industrial",
                "contractId": "CT-1",
                "effectiveDate": "2026-06-01",
                "expirationDate": "2026-05-01",
            },
        }

        result = validate_document(payload)

        self.assertFalse(result["isValid"])
        self.assertTrue(any(issue["rule"] == "contract.dateRange" for issue in result["exceptions"]))

    def test_unapproved_vendor_is_warning(self):
        payload = {
            "documentId": "DOC-4",
            "documentType": "compliance_form",
            "confidence": 0.95,
            "extractedFields": {
                "vendorName": "Unknown Vendor",
                "formType": "Supplier Safety Certification",
                "certificationDate": "2026-04-15",
                "authorizedSigner": "Jordan Lee",
            },
        }

        with patch.dict("os.environ", {"APPROVED_VENDORS": "Contoso Supplies"}):
            result = validate_document(payload)

        self.assertTrue(result["isValid"])
        self.assertTrue(any(issue["rule"] == "vendor.approval" for issue in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
