# Community deployment runbook

This is a proposed operating model for a supervised pilot. Aegis is not currently production-ready and should use synthetic data until the controls below are implemented.

## Roles

- **Resident or caller:** describes a suspicious contact and receives immediate safety guidance.
- **Intake helper:** helps enter the case without requesting unnecessary sensitive details.
- **Reviewer:** handles required follow-up and records the disposition.
- **Program owner:** approves policy versions, training, access, retention, and incident response.

## Intake flow

1. If the contact is active, help the resident end it first.
2. Ask for the scammer's wording and requested action, not passwords, full account numbers, or identity numbers.
3. Record whether money was sent, credentials were shared, a link/software was opened, or the person remains connected.
4. Run Aegis and read the safety plan aloud if useful.
5. Print or copy the minimized action summary for the resident or a trusted person.

## Review priorities

- **Immediate:** money sent, active account takeover, current remote device control, or credible threat to physical safety. Use known-good provider or emergency channels; do not use contact details supplied by the suspicious party.
- **Prompt:** credentials/codes shared, software installed, or critical policy score.
- **Routine:** cases requiring independent verification but without known exposure.

A production queue should have configurable service targets, ownership, reassignment, reminders, and supervisor escalation. The prototype deliberately does not pretend those controls exist.

## Reviewer checklist

1. Confirm the resident is no longer communicating with the suspicious party.
2. Determine the exposure type and affected provider/device.
3. Use a phone number from a physical card, statement, or independently found official site.
4. Preserve receipts and messages without circulating them unnecessarily.
5. Record confirmed scam, likely safe, or needs follow-up with a concise note.
6. Give the resident a calm summary of what will happen next.

## Privacy and retention

- Collect the minimum information needed for triage.
- Never put passwords or authentication codes in notes.
- Define a short retention period and a documented deletion process before a real pilot.
- Encrypt data in transit and at rest, separate organizations, and use role-based access.
- Log access and policy changes. Do not expose the review queue publicly.

## Pilot exit criteria

- Independent security and privacy review.
- Authentication, authorization, tenant isolation, encryption, backups, and deletion.
- A larger independently labeled evaluation set with subgroup analysis.
- Moderated usability and comprehension testing with older adults and staff.
- Documented false-negative response, incident escalation, and downtime procedures.
- Named policy owner and approved change process.
