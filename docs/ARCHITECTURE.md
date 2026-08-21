# Architecture

## Objective

Aegis is designed around one boundary: language models may help interpret and communicate, but they do not own consequential safety decisions.

## Request lifecycle

```mermaid
sequenceDiagram
    participant U as User / community staff
    participant API as Intake API
    participant O as Aegis orchestrator
    participant T as Deterministic tools
    participant M as Narrative provider
    participant H as Human reviewer
    participant DB as SQLite audit store

    U->>API: Structured case description
    API->>API: Validate types, length, channel
    API->>O: CaseInput
    O->>T: extract_indicators(case)
    T-->>O: Evidence with weights
    O->>T: score_risk(indicators)
    T-->>O: Score, tier, confidence, synergies
    O->>T: build_safety_plan(case, score)
    T-->>O: Locked steps and escalation decision
    O->>M: Bounded context + authoritative score
    alt Provider succeeds
        M-->>O: Structured narrative
    else Provider fails or output is invalid
        O->>O: Deterministic narrative fallback
    end
    O->>DB: Assessment + component trace
    O-->>U: Evidence-backed assessment
    opt Human review required
        H->>API: Disposition and note
        API->>DB: Append review record
    end
```

## Component boundaries

### Intake validation

`CaseInput.from_mapping` validates the body before it reaches the agent. It constrains channels, field lengths, types, and minimum useful context. Separate impact flags distinguish an active caller, device exposure, credential exposure, and money sent so the safety policy can produce targeted recovery steps.

### Indicator extraction

`extract_indicators` identifies concrete features such as:

- unusual or hard-to-reverse payment methods;
- artificial urgency or secrecy;
- threats and authority impersonation;
- family emergency impersonation;
- remote device access;
- requests for credentials or identity data;
- unexpected rewards; and
- unsolicited links.

Every indicator contains a label, category, policy weight, evidence excerpt, and explanation.

### Risk policy

`score_risk` is deterministic and versioned. In addition to additive evidence, it models combinations that are more concerning together: for example, a threat plus a hard-to-reverse payment request.

This simple policy is intentionally interpretable. A production version could replace or supplement it with a trained classifier, but the classifier would still need calibrated thresholds and a reviewable rationale.

### Safety policy

`build_safety_plan` executes before model generation. The resulting steps and escalation decision are never handed back to the model for revision.

### Narrative providers

Providers implement one interface:

```python
generate(case, indicators, score) -> Narrative
```

Available implementations:

- `TemplateProvider`: deterministic and offline;
- `OpenAIResponsesProvider`: strict structured output through the Responses API; and
- `VLLMProvider`: local OpenAI-compatible chat-completions endpoint.

Provider errors fail closed to `TemplateProvider`.

### Human review

A review is required when:

- the score enters the critical tier; or
- the user indicates money or sensitive information may already have been shared;
- a link was opened or software installed;
- credentials or verification codes were shared; or
- money was sent.

The reviewer records one of three dispositions: confirmed scam, likely safe, or needs follow-up.

### Persistence

SQLite stores the assessment as JSON alongside indexed score, tier, creation time, and escalation state. Before persistence, a minimization layer redacts common Social Security and card-number formats from intake text. This is defense in depth, not a guarantee that all sensitive data is detected. Each operation opens a short-lived connection, which is safe for the threaded standard-library server at demonstration scale.

## Deployment modes

The Python application is the authoritative implementation and includes the HTTP API, provider boundary, SQLite audit store, server-side minimization, and integration tests.

The public GitHub Pages demo uses a browser adapter for the deterministic policy and local browser storage for assessments and review dispositions. It has no API key and transmits no assessment to an Aegis backend. The provider label makes this mode visible. The duplicated browser policy is a deliberate static-hosting tradeoff; production would publish one versioned policy artifact to both runtimes or use only the server API.

## Why not a multi-agent graph?

The workflow is mostly sequential, the safety tools are deterministic, and the narrative model has one bounded responsibility. Multiple model personas would add cost and failure modes without adding useful independence. The explicit orchestrator provides the agentic properties this problem needs: tool coordination, state transitions, fallback behavior, observability, and human escalation.

## Production evolution

A production roadmap would include:

- authenticated users and role-based review queues;
- encryption and managed persistence;
- PII detection and configurable retention;
- external reputation tools behind strict timeouts;
- a larger independently labeled evaluation corpus;
- model/policy shadow testing and drift dashboards;
- multilingual accessibility testing;
- queue-backed async execution; and
- organization-specific reporting and escalation policies.
