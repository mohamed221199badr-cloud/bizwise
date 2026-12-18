# Testing

> Status: testing strategy. No application code or tests exist yet.

## Strategy

Test behavior and failure paths, not only successful paths.

- Unit tests for domain rules, normalization, validation, and duplicate detection.
- Integration tests for import batches, staging, review, approval, and persistence.
- API tests for authentication, authorization, tenant isolation, validation, and error formats.
- Database tests for constraints and tenant-isolation controls once the strategy is approved.
- Regression tests for every fixed defect.
- Import/export tests with synthetic messy files.
- AI evaluation tests before any AI capability is trusted with business data.

## First-slice acceptance criteria

- The original uploaded file is preserved unchanged.
- Invalid rows produce clear errors and do not create customers.
- Possible duplicates require a human decision.
- Only approved rows become customer records.
- Imported and manually created customers use the same model and API.
- Import history shows upload, mapping, approval, and rejection actions.
- One business cannot access another business's imports or customers.
- No record is silently overwritten or deleted during cleaning.
- Re-importing the same file warns instead of silently creating duplicates.

## Reporting rule

Report actual test totals from real runs: total, passed, and failed. Never claim a test passed unless it was executed.
