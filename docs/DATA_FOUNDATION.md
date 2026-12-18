# Data Foundation

## Purpose

The Data Foundation is the first major platform component. It turns scattered, paper-based, remembered, or newly captured information into structured, reliable business data.

## Two complementary capabilities

### Data Onboarding

For information that already exists:

- Excel/CSV import in the first slice.
- PDF, document, image, and OCR extraction in later approved slices.
- Column mapping.
- Normalization and cleaning.
- Duplicate detection.
- Missing-field and validation reporting.
- Human review and approval.
- Import history, transformation records, and error reporting.

Critical rule: never silently overwrite or destroy original source data.

### Operational Data Capture

For new information created during daily work:

- Manual data entry.
- Configurable forms.
- Customer registration.
- Later: order and transaction recording, employee interfaces, API capture, Telegram, and POS integrations.

## Safe import pipeline

```mermaid
flowchart TD
    A[Upload or extraction] --> B[Preserve original source]
    B --> C[Create import batch and staging records]
    C --> D[Map columns]
    D --> E[Normalize values]
    E --> F[Validate records]
    F --> G[Find duplicate candidates]
    G --> H{Human review}
    H -->|Approve| I[Create trusted records]
    H -->|Reject| J[Keep batch and rejection history]
```

Staging records are not trusted business records. Only approved records enter the structured business database.

## Traceability

Each approved record should be traceable to its source or capture path, import batch where applicable, transformations applied, validation issues, duplicate decision, approving user, and approval time.

## Duplicate policy

The system may identify possible duplicates, but it must not silently merge uncertain records. Identity rules and merge behavior still require an explicit decision before implementation.

## First-slice boundary

The first slice covers customer Excel/CSV onboarding plus manual customer creation. OCR, paper extraction, orders, payments, inventory, Telegram, POS, and AI extraction are excluded.
