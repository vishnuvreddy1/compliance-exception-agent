# Dataverse Schema

Use a publisher prefix such as `hdc` or your own solution prefix.

## Table: Document Intake

Logical name: `hdc_documentintake`

| Column | Type | Notes |
| --- | --- | --- |
| `hdc_name` | Text | File name or document title. |
| `hdc_documentid` | Text | Stable document ID from Power Automate. |
| `hdc_sharepointurl` | URL | Source document link. |
| `hdc_documenttype` | Choice | Invoice, Contract, Compliance Form. |
| `hdc_status` | Choice | New, Processing, ReadyForDataverse, Exception, Rejected, Processed. |
| `hdc_confidencescore` | Decimal | Azure AI Document Intelligence confidence. |
| `hdc_uploadedon` | Date and time | SharePoint created date. |
| `hdc_processedon` | Date and time | Flow completion time. |
| `hdc_rawextractionjson` | Multiline text | Full extraction response or normalized payload. |

## Table: Extracted Document Data

Logical name: `hdc_extracteddocumentdata`

| Column | Type | Notes |
| --- | --- | --- |
| `hdc_documentintakeid` | Lookup | Lookup to Document Intake. |
| `hdc_vendorname` | Text | Vendor or counterparty. |
| `hdc_invoicenumber` | Text | Invoice-only field. |
| `hdc_contractid` | Text | Contract-only field. |
| `hdc_formtype` | Text | Compliance form type. |
| `hdc_effectivedate` | Date only | Contract effective date. |
| `hdc_expirationdate` | Date only | Contract expiration date. |
| `hdc_certificationdate` | Date only | Compliance certification date. |
| `hdc_totalamount` | Currency | Invoice total. |
| `hdc_compliancecategory` | Choice | Safety, Vendor, Legal, Financial, Other. |

## Table: Validation Result

Logical name: `hdc_validationresult`

| Column | Type | Notes |
| --- | --- | --- |
| `hdc_documentintakeid` | Lookup | Lookup to Document Intake. |
| `hdc_rule` | Text | Rule identifier, for example `invoice.amount`. |
| `hdc_passed` | Yes/No | False for exceptions; true for tracked successful rules if desired. |
| `hdc_severity` | Choice | Low, Medium, High, Critical. |
| `hdc_message` | Multiline text | Business-readable validation message. |

## Table: Document Exception

Logical name: `hdc_documentexception`

| Column | Type | Notes |
| --- | --- | --- |
| `hdc_documentintakeid` | Lookup | Lookup to Document Intake. |
| `hdc_exceptiontype` | Text | Validation, Extraction, AI Anomaly, Dataverse Write Failure. |
| `hdc_aisummary` | Multiline text | Azure OpenAI or Copilot-generated summary. |
| `hdc_recommendedaction` | Multiline text | Suggested next step. |
| `hdc_assignedteam` | Text | Compliance, AP, Legal, Vendor Management. |
| `hdc_resolutionstatus` | Choice | Open, In Review, Resolved, Rejected. |

## Table: Approved Vendor

Logical name: `hdc_approvedvendor`

| Column | Type | Notes |
| --- | --- | --- |
| `hdc_name` | Text | Vendor display name. |
| `hdc_vendorcode` | Text | ERP or Dynamics vendor number. |
| `hdc_taxidlast4` | Text | Optional matching hint. |
| `hdc_isactive` | Yes/No | Validation should only accept active vendors. |
