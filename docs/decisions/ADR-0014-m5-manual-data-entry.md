# ADR-0014: M5 Manual Data Entry

Status: Accepted by Mohamed and implemented locally (19 December 2026). Not committed, pushed, or deployed.

## Decisions
- Manual customer: name and phone required; email, address, notes optional.
- Duplicate phone inside one business: warn with existing customers (409 customer_duplicate_warning); a second record requires explicit confirm_duplicate. Never silent merge.
- Phone is normalized for matching/search (digits, Arabic-Indic digits converted, +/00 international marker) while the original text is preserved for display.
- Customers: create, paginated list, search by name or phone, update. Products: owner list including inactive, search by name, update name/description/price/active.
- No delete in M5; soft-delete and audit decisions remain open.
- Writes owner/admin; reads any member; non-members see business_not_found.

## Alternatives
- Name only: faster, weak identity and duplicate detection. Rejected.
- Name+phone+address required: complete records, high friction. Rejected.
- Strict phone uniqueness: clean, breaks shared family phones. Rejected.
- Silent duplicate creation: fast, corrupts data from day one. Rejected.
- Store phone as typed only: simple, same customer enters three times in three formats. Rejected.
- Force international format on users: clean data, hostile entry. Rejected.

## Limitations
- Normalization is format-level, not carrier validation; country inference is not attempted for local numbers.
- Duplicate warning is application-level; two simultaneous creates can both pass. A partial unique index was rejected because confirmed duplicates are legitimate.
