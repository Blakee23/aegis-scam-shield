# Security and safety

## Intended use

Aegis is a decision-support prototype for scam triage. It should help someone pause, identify warning signs, verify independently, and involve a trusted person. It is not a substitute for a bank, law-enforcement agency, attorney, cybersecurity incident responder, or emergency service.

## Threat model

| Risk | Current control | Production requirement |
| --- | --- | --- |
| Prompt injection in suspicious text | User text is data, model has no action tools, policy executes first | Adversarial evals and provider-level input monitoring |
| Model weakens safety advice | Model cannot edit score, steps, or escalation | Signed/versioned policies and change approval |
| Model outage or invalid JSON | Deterministic fallback | Circuit breaker, provider telemetry, alerting |
| Cross-site scripting | UI inserts assessment content with `textContent` | CSP reporting and automated browser security tests |
| Oversized or malformed input | 128 KB body cap and field validation | Gateway limits and abuse detection |
| Secret exposure | Keys remain server-side and `.env` is ignored | Managed secret store and key rotation |
| Unauthorized assessment access | Local-only default binding | Authentication, authorization, tenant isolation |
| Sensitive-data retention | Synthetic data is recommended; common SSN/card formats are redacted before SQLite persistence | Encryption, stronger PII detection, retention controls, consent, deletion workflow |
| Automated consequential action | No payment, account, message, or reporting tools exist | Explicit approvals, least privilege, idempotency, action logs |
| Misleading confidence | Confidence describes policy match strength, not certainty | Calibration against representative labeled cases |

## Safety invariants

The current implementation enforces these invariants:

1. The model cannot lower the deterministic risk score.
2. The model cannot remove policy-generated safety steps.
3. Critical risk requires human review.
4. Device, credential, financial, or generic prior exposure requires human review.
5. Common SSN and card-number formats are minimized before server persistence.
6. Provider failure returns a safe deterministic narrative.
7. No component automatically contacts a third party or changes an account.
8. The interface does not render untrusted assessment text as HTML.

## Data handling

- Use only synthetic data for the public demonstration.
- Do not commit `.env` or the SQLite database.
- Do not enter passwords, full financial account numbers, Social Security numbers, or real client records.
- The local database is for demonstration and is not encrypted at rest.
- Redaction is best-effort defense in depth; it is not a substitute for avoiding sensitive input.
- The public static demo stores assessment and review data in the visitor's local browser storage and does not send it to an Aegis backend.

## Reporting a vulnerability

Please open a private security advisory through the GitHub repository rather than posting sensitive details in a public issue.
