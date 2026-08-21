# Case study: building Aegis

## Context

A person facing a suspicious message often does not need more information first. They need the moment slowed down, the warning signs made visible, and a safe path to verification.

Aegis turns that product need into a bounded agent workflow with deterministic safety controls and human review.

## Product question

How can an AI system help triage a suspicious contact without creating a second source of overconfidence or unsafe instructions?

## Design response

I separated the workflow into deterministic and probabilistic responsibilities.

The deterministic layer owns:

- evidence extraction;
- policy scoring;
- mandatory safety steps;
- escalation thresholds; and
- audit persistence.

The model layer owns:

- calm plain-language explanation; and
- short questions that support independent verification.

This means a polished model response cannot override the safety policy. The system also remains useful without a model connection.

## Evaluation loop

The first policy run achieved:

- 83.3% exact risk classification;
- 100% dangerous-case recall; and
- 91.7% escalation accuracy.

The failures revealed three boundary problems: threat-plus-payment did not cross the critical threshold, prize-plus-payment did not require review, and an unsolicited link landed just below the guarded tier.

I added two explicit interaction rules and corrected the guarded boundary, then reran the same suite. The revised policy achieved 100% on all three metrics across the original 12 synthetic cases.

I later expanded the suite to 15 cases to cover an active caller, a clicked link, and money already sent. The current policy achieves 100% exact classification, dangerous-case recall, and escalation accuracy on those included cases, with 11 unit/integration tests passing. The suite is intentionally described as a regression suite, not a production benchmark.

## Engineering constraints

The development environment contained Python 3.12 but no package installer or Node runtime. That constraint led to a portable implementation:

- standard-library HTTP server and JSON API;
- SQLite persistence;
- `urllib` model adapters;
- vanilla HTML, CSS, and JavaScript; and
- `unittest` integration coverage.

The result has zero third-party runtime dependencies and starts with one command.

## What I would measure next

- Recall by scam family, channel, and wording style.
- False-positive rate on legitimate high-pressure communications.
- Calibration of risk tiers against independently labeled cases.
- Review completion time and reviewer disagreement.
- Comprehension and task completion with older adults.
- Provider latency, structured-output validity, tokens, and cost.
- Performance across languages and accessibility needs.

## System capabilities

- Agent orchestration and bounded tool use.
- Human-in-the-loop workflow design.
- Structured LLM output and local-model portability.
- Evaluation-driven policy iteration.
- Observability and graceful degradation.
- Product judgment grounded in real operational experience.
- Safety, privacy, and accessibility awareness.
