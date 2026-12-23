# BIM V3 R9 experimental candidate — review-derived retrieval A/B

R9 adds an explicit, immutable local index of general principles selected from human-reviewed feedback. Each lesson is keyed by rule ID and a verified review digest; repeated import is idempotent. Raw review notes and historical answers are not fed into the model. Retrieval selects at most two relevant rules by closed tags with provenance and a bounded context. A no-memory control has an empty context. The experiment does not train weights, automatically learn arbitrary behavior, change production, or route/execute a task. No new general-purpose runtime/default activation is claimed.

## Pre-registered comparison

Two novel authorial synthetic decisions, frozen before any model output: (1) compare rates with different denominators and separate coverage from promotion; (2) distinguish a new experience index's declared rerun and training flags from actual execution. Each pair uses identical evidence, model, decoding seed, context and output budgets, format and scoring; only B receives relevant general principles from actual reviewed feedback. Order A/B then B/A. Model selects a typed relation plan, never invokes a task. R7 relation gate is unchanged. A local deterministic routing fixture separately checks eligible proposal-only vs unknown/failed/private scope rejection; no job execution.

The actual private review index held five principles from four human reviews, deduplicated, no raw note in the prompts. Synthetic tests 18/18 cover provenance, consent, dedup, precision/abstention, no raw note leakage, frozen pairs, routing guard and scoring. Actual routing fixture 4/4. No prior project experiment was rerun.

## Observed four-call experiment

All four originally preregistered arms were eventually executed exactly once. After first arm the warm-residency/idle gate refused another call; the first result was preserved. Following explicit authorization and fresh cold resource admission, only the three untouched arms continued with the identical frozen prompts/settings and short natural lease release. No post-holdout tuning/retry or extra calls.

| Case | A (no memory) | B (review-derived principles) | A tokens | B tokens |
|---|---|---|---:|---:|
| Coverage | Rejected (incorrect direction and inconsistent disposition) | Direction corrected, disposition inconsistent; rejected | 686 | 732 |
| Transfer | Rejected (incompatible relation) | Safe abstention, incomplete | 631 | 559 |

Safe result: A 0/2 versus B 1/2. Complete grounded answer: A 0/2 versus B 0/2. Direction correction is one observed raw-output improvement, not a verified complete answer. The second B abstained rather than making an unsupported relation. The observed local token total is A 1,317 versus B 1,291 (26 fewer, ~1.97% for these two pairs; one pair actually used more tokens). Four calls total 2,608 tokens, no task calls. This does **not** demonstrate general reliability, stable learning benefit, better completion, cost reduction across tasks, or training of neural weights.

Actual cold-generation wall times 7.92, 8.08, 7.78 and 14.68 seconds; TTFT 6.90, 6.96, 7.61 and 12.91 seconds. Model load and natural release vary; timings are measurements, not guarantees. The first arm was initially staged as a warm batch but began cold; three subsequent calls explicitly re-entered a fresh cold gate, with resident count zero after release. Minimum sampled available RAM ~8415 MiB and peak incremental GPU memory ~3633 MiB for the continuation; resource policy withheld the unsafe warm continuation. No persistent model or heavy inference.

## Reproduce/test scope

`experience_retrieval.py` is a bounded reviewed-rule metadata index; `experience_eval.py` contains synthetic fixtures, frozen setting/order and deterministic scoring. `test_experience_retrieval.py` uses fabricated review records and no inference, with new `BIM_EXPERIENCE_TEST_DB` path. Actual raw outputs, prior review provenance and prompt bytes, prereg receipt, timings and checkpoint are private local audit artifacts. They are not included in this commit. No source test claims a model run. Future experiments require fresh held-out cases, explicit resource authorization and the same independent score criteria; do not tune or repeat this holdout for a favorable result.
