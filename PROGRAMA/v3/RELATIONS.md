# BIM V3 R7 candidate — verified relation summaries

R7 separates a model's **plan** from the native engine's **summary**. The existing R6 factual claim/prose mode remains an explicit fallback. No real model inference was run for this round; the new model-to-plan option is implemented but not yet homologated with a real model. A manual preview option runs the exact same relation gate without calling the model. Both are read-only discussion operations on selected existing verified receipts, and cannot create, reprioritize or execute tasks. The previous R6/raw history is preserved.

## Bounded argument contract

Choose one or two archived receipts and one to six typed cards from R6's exact-proof attachment. The plan schema contains only `disposition` and `relations`. Each relation has `kind`, selected card `ids`, and closed `assertion`. The model cannot provide prose, numerical values, arbitrary commands, new facts, task actions, or a promotion decision in this contract.

- `compare: lt/gt/eq` requires same unit, exact same receipt/document evidence and corresponding sibling metric paths; percentage denominators must use corresponding source-field names. Direction is recomputed from exact fractions. The renderer gives the observed values, ratios and difference; this is not a causal finding or evidence of general superiority.
- `describe: fact` renders one selected value from its typed card.
- `transfer_index: metadata_only` requires same-source cases count and exact boolean fields `execution_required_for_import=false` and `training_eligible=false`. It describes index metadata, not actual execution/import, adjustment of parameters or model training.
- `gate: pass/fail` requires exact `gate.passed` boolean; experiment gate result is not project homologation.
- `insufficient_evidence` with no relations returns an explicit abstention. Unknown IDs, duplicate or contradictory relations, omitted selected facts, different evidence sources/metric fields/denominators, bad ratio/value, unknown operation, malformed plan or truncated output are rejected before any summary.

The natural-language summary is assembled by deterministic native rules, explicitly labeled as engine-generated, not stated as a model quote. Raw plan and rejection reasons remain inspectable. Labels and scopes are operator annotations, not a general semantic guarantee. No unsupported decision or project-wide claim is promoted. It is a finite evidence relation vocabulary, not arbitrary reasoning or natural conversation.

The prior RIP Regras/Metacog/Receitas job is specific to a bounded program/recipe generation workflow, not a verified read-only debate relation adapter. R7 therefore uses native deterministic validation, with existing actual New API receipt data as evidence. It does not dispatch new jobs or claim those three engines executed during debate.

## Proof scope

- Synthetic A/B **contract** test: four eligible cases (including prior error patterns and unseen ratio/gate); R6 intentionally produced no fully verified prose summary, while R7's manually authored valid plans rendered 4/4 bounded summaries. 12/12 negative relation plans rejected; explicit abstention, malformed/truncated records also verified. This is not a measured improvement in LLM accuracy, model quality or safety outside the finite grammar. Run `python -B test_discussion_relations.py`.
- Actual isolated Windows candidate UI preview: real historic verified receipt facts, operator-provided plan, native renderer produced a coherent ratio comparison and distinct transfer-index explanation. Contradictory direction rejected; unresolved evidence abstained. No model inference, no new native job, same exact queue shape and durable state. No real model plan was generated. Private receipts, screenshots and conversation history remain local and are omitted from this source-only commit.
- Future real-model plan test requires explicit authorization and live R6 resource gates; no auto retry or warm model. General conversation is not homologated.
