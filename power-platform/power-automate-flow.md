# Power Automate Flow: Autonomous Document Intake Processor

Flow type: Automated cloud flow

Trigger:

- SharePoint - When a file is created in a folder
- Site Address: your compliance site
- Folder: `/Shared Documents/Compliance Intake/Incoming`

## Actions

1. Initialize variable: `DocumentId`
   - Value: SharePoint file identifier or a generated GUID.

2. Get file content
   - Use the file identifier from the trigger.

3. Create Dataverse row: `Document Intake`
   - Status: `Processing`
   - Document name: SharePoint file name
   - SharePoint URL: link to item
   - Uploaded on: trigger created timestamp

4. Call Azure AI Document Intelligence
   - Use a prebuilt model for invoices or a custom model for contracts/compliance forms.
   - Store the raw response for traceability.

5. Compose normalized validation payload
   - Shape the extraction response into:

```json
{
  "documentId": "DOC-001",
  "documentType": "invoice",
  "sourceUrl": "https://tenant.sharepoint.com/sites/compliance/...",
  "confidence": 0.93,
  "extractedFields": {
    "vendorName": "Contoso Supplies",
    "invoiceNumber": "INV-1042",
    "invoiceDate": "2026-05-18",
    "dueDate": "2026-06-17",
    "totalAmount": "4920.55"
  }
}
```

6. Call the validation custom connector
   - Connector definition: `power-platform/custom-connector-openapi.yaml`
   - Action: `ValidateDocument`

7. Condition: `isValid` equals `true`

8. If valid:
   - Create Dataverse row: `Extracted Document Data`
   - Create Dataverse validation warning rows if warnings exist
   - Update `Document Intake` status to `Processed`
   - Move SharePoint file to `/Processed`

9. If invalid:
   - Create Dataverse validation result rows from `exceptions`
   - Create Dataverse row: `Document Exception`
   - Update `Document Intake` status to `Exception`
   - Move SharePoint file to `/Exceptions`
   - Optional: post Teams notification to compliance operations

## Copilot Studio Exception Agent Actions

Create actions that call Power Automate flows or Dataverse queries:

- List open document exceptions
- Summarize exception details
- Reassign exception
- Mark exception resolved
- Reprocess document after correction

Recommended topics:

- "Show failed documents from today"
- "Why did this document fail?"
- "Summarize this invoice exception"
- "Reprocess this document"
