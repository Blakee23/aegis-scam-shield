# Aegis

### Human-centered fraud defense

Aegis is a human-in-the-loop scam-triage agent designed for older adults and the community staff who support them. [Try the live demo](https://blakee23.github.io/aegis-scam-shield/). It turns the description of a suspicious contact into:

- an evidence-backed risk score;
- a plain-language explanation;
- a policy-locked safety plan;
- an observable agent trace; and
- an auditable human-review gate for consequential cases.

All demonstration and evaluation cases in this repository are synthetic. No client data is included.

> Aegis is a decision-support prototype. It is not legal, financial, cybersecurity, or emergency advice.

## Why this is an agent—not a chatbot

Aegis coordinates bounded components with explicit responsibilities:

```mermaid
flowchart LR
    A[Structured intake] --> B[Indicator extraction tool]
    B --> C[Deterministic risk policy]
    C --> D[Policy-locked safety plan]
    D --> E[Bounded narrative model]
    E --> F{Human review gate}
    F -->|Required| G[Reviewer disposition]
    F -->|Not required| H[Independent verification]
    B & C & D & E & F --> I[(Audit trace)]
```

The model is intentionally not the final authority. It may improve readability, but it cannot lower the policy score, remove safety steps, or bypass required human review. If a hosted or local model fails, Aegis falls back to a deterministic narrative and preserves the policy decision.

## What stands out

- **Runs with zero third-party runtime dependencies.** Anyone can clone the repository and start it with Python 3.11+.
- **Provider-flexible.** Use the offline template provider, OpenAI's Responses API with strict structured output, or a local OpenAI-compatible vLLM endpoint.
- **Human-in-the-loop by construction.** Critical risk and possible prior exposure require a recorded review disposition.
- **Observable.** Every assessment shows component status, timing, and the reason for the review decision.
- **Evaluation-driven.** A synthetic regression suite checks risk classification, dangerous-case recall, and escalation behavior.
- **Senior-first and accessible.** Immediate-help guidance, targeted recovery paths, simple view, large text, high contrast, read-aloud, print/copy, keyboard focus, reduced motion, and an offline safety card are included.
- **Operational, not just analytical.** A staff review queue closes the loop on critical and prior-exposure cases.
- **Privacy-minimizing.** The server redacts common SSN and card-number formats before persistence; the public static demo stores assessments only in the visitor's browser.
- **Security-minded.** Input limits, output escaping, restrictive browser headers, same-origin APIs, server-side secrets, and a documented threat model are included.

## Verified baseline

On the included 15-case synthetic regression suite:

| Metric | Result |
| --- | ---: |
| Exact risk classification | 100% |
| Dangerous-case recall | 100% |
| Escalation accuracy | 100% |
| Unit and integration tests | 12 passing |

These results validate the included cases and policy behavior only. They are not a production performance claim. A real deployment would require a larger, independently labeled dataset, representative demographic testing, ongoing drift monitoring, and professional review.

## Quick start

Requirements: Python 3.11 or newer.

```bash
python3 run.py
```

Open `http://127.0.0.1:8080`.

No API key is needed in the default offline mode.

Run the tests:

```bash
python3 -m unittest discover -s tests -t . -v
```

Run the evaluation suite:

```bash
PYTHONPATH=src python3 -m aegis.evals
```

## Model providers

Copy `.env.example` to `.env` and choose one provider.

### Offline deterministic mode

```dotenv
AEGIS_PROVIDER=template
```

This is the default. It is ideal for reviewing the architecture and running deterministic tests.

### OpenAI Responses API

```dotenv
AEGIS_PROVIDER=openai
OPENAI_API_KEY=your_key
AEGIS_OPENAI_MODEL=gpt-5.4-nano
```

The adapter requests a strict JSON-schema narrative through the Responses API. The deterministic score and safety plan are calculated before the request and remain authoritative.

### Local vLLM

Point Aegis at any running OpenAI-compatible vLLM endpoint:

```dotenv
AEGIS_PROVIDER=vllm
AEGIS_VLLM_BASE_URL=http://127.0.0.1:8000/v1
AEGIS_VLLM_MODEL=Qwen/Qwen2.5-7B-Instruct
AEGIS_VLLM_API_KEY=local
```

The exact model identifier should match the model served by your local endpoint.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service and provider health |
| `GET` | `/api/config` | Public runtime configuration |
| `GET` | `/api/demo-cases` | Synthetic demonstration cases |
| `GET` | `/api/metrics` | Deterministic evaluation metrics |
| `POST` | `/api/analyze` | Create and persist an assessment |
| `GET` | `/api/assessments` | List recent assessments for the review queue |
| `GET` | `/api/assessments/{id}` | Retrieve an assessment |
| `POST` | `/api/assessments/{id}/review` | Record human disposition |

Example:

```bash
curl -X POST http://127.0.0.1:8080/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{
    "channel": "phone",
    "claimed_identity": "Bank security",
    "requested_action": "Move money to a safe account",
    "description": "The caller said this is urgent and told me to move my money to protect it."
  }'
```

## Engineering decisions

1. **Deterministic policy before generation.** High-stakes actions should not depend on a model producing the same answer twice.
2. **Structured output at the boundary.** Hosted model output is constrained to a narrow narrative schema and validated again locally.
3. **Graceful degradation.** Provider errors trigger a safe offline explanation without losing the assessment.
4. **Explicit orchestration.** A small stateful loop is easier to test and inspect than an unnecessary multi-agent graph.
5. **No client-side secrets.** API keys are read only by the server.
6. **Recovery paths reflect impact.** Money sent, credentials shared, software installed, and active contact each produce different next steps.
7. **Synthetic data by default.** The workflow can be demonstrated without exposing vulnerable people or client records.

See [Architecture](docs/ARCHITECTURE.md), [Security and safety](SECURITY.md), [operational runbook](docs/OPERATIONS_RUNBOOK.md), [accessibility notes](docs/ACCESSIBILITY.md), and the [project case study](docs/CASE_STUDY.md) for more detail.

## Live demo architecture

The GitHub Pages demo uses the same deterministic policy concepts in a browser adapter and keeps assessment data in local browser storage. This makes the public demo usable without a backend or API key. The Python implementation remains the authoritative version: it adds validated HTTP endpoints, SQLite persistence, server-side minimization, provider adapters, and integration tests. The UI displays “BROWSER-TEMPLATE” when static mode is active so the boundary is visible rather than hidden.

## Evidence base

The policy vocabulary is informed by the FTC's guidance on common scam tactics: unexpected contact, urgency, and demands for particular payment methods. The interface emphasizes slowing down, independently verifying the story, and involving someone trusted.

- [FTC: Guiding Principles to Help Older Adults Spot Fraud](https://consumer.ftc.gov/system/files/consumer_ftc_gov/pdf/Guiding%20Principles%20to%20Help%20Older%20Adults%20Spot%20Fraud.pdf)
- [FTC: Addressing Scams Affecting Older Adults](https://consumer.ftc.gov/features/addressing-scams-affecting-older-adults)
- [OpenAI: Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- [OpenAI: Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

## Author

Blake Murrell — [GitHub](https://github.com/Blakee23) · [LinkedIn](https://www.linkedin.com/in/blake-murrell)

Licensed under the MIT License.
