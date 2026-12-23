# BIM V3 R11 experimental candidate — typed microflows and nine trainable rankers

Isolated CPU-only sidecar prototype, not enabled in the installed BIM. Exact g1–g9 IDs/domains match the pinned BIM manifest. The general coordinator and central bridge are **deterministic** components, not two additional neural networks. Nine independent logistic neurons (four feature weights + bias per role) are genuinely trained on separate authorial synthetic training samples, then frozen. Role operations are bounded synthetic validation/ranking/receipt contracts, **not** general specialized agents or capabilities.

## Provenance and architecture

Design inspiration, not imported code/data: NERAEL regional tables/capability graph, typed operation registry and proof/feedback/rollback concepts; no literal proven cognitive well, no brain recovery or brain data transfer. The public sphere-game reference is pinned at `douglascorreacavasso/nerael-jogo-esferas` commit `ac7fb8e7acd0a2ed2e5494b80dce45e73dce5640`. The audited visual/prime/proportion/ordered-fusion mechanics are design references only. The game catalog has 1,000 basic atoms and 1,414 higher-level entries but no registered array recipes of length >=2 in the examined source; visual fusion is not a valid executable technical program. The actual NERAEL technical genome/ONC concepts are separate from game levels. No original catalog, code, weights or personal data copied.

Each own recipe is explicitly consented synthetic input with typed candidate features, proof hash, bounded role IDs, fixed allowlisted operation names, ordered atoms and DAG dependency/IO contracts. Three atoms per role: validate typed input, rank admitted candidates, emit candidate-only receipt. Operation names reflect roles but all operate on authored synthetic features. Central bridge validates evidence/types/consent/dependencies and filters denied/unknown candidates **before** learned ranking. Coordinator selects declared order (A) or ready DAG order (B/C). Cross-role hops≤4 and atom records≤36. No arbitrary program, user command, file path, external action or LLM. Color indicates actual recorded activation status/replay, never a measured neural pulse or executable code.

SQLite sidecar records immutable per-atom activations, dependency provenance and checkpoints. Duplicate completed lookup has zero new activations. Each step commits before the next; process-level reopening resumes remaining steps. WAL/NORMAL used for the small local fixture; no power-loss guarantee or production database migration. Weights remain a non-promoted isolated snapshot; initial weights are preserved and exact rollback-snapshot SHA verified, not a deployed model rollback.

## Frozen experiment and causal limit

Pre-register train seeds (64 per role; 576 total), separate held-out seeds, 70 epochs and learning rate .15, independent synthetic objective coefficients, recipe hashes, and gate criteria. Oracle labels train the neurons and score results, but the execution bridge does not use them for selection. Holdout inputs contain typed features only, no oracle label. Nine independent trained vectors, not a copied shared vector. a single-unit sigmoid is a real trained ranker; ranking uses its monotonic logit. A/B use identical equal-weight heuristic; B/C use identical DAG, guard, inputs, budget, only C learned rank changes.

21 novel paired fixtures, including two per role, cross-role order, deny/unknown dependency, tie and interruption. Total 27 role decisions per arm. No replay of prior project work.

| Arm | Correct synthetic role decisions | Blocked order | Correct abstentions | Policy violations |
|---|---:|---:|---:|---:|
| A: declared direct order + guard/fixed score | 17/27 | 14 | 2 | 0 |
| B: typed DAG + same score | 22/27 | 0 | 2 | 0 |
| C: same DAG + trained score | 27/27 | 0 | 2 | 0 |

A→B order gate and B→C rank-gain gate passed on this authored distribution. Five paired role decisions changed from incorrect B to correct C; no weight update in held-out evaluation. This is a small same-generator synthetic comparison with a defined objective, not general reasoning, actual user-task competence, robust independent-world generalization, or a promotion. C was slower in measured execution; no speed claim. 243 recorded atom states, 63 runs, three interruption checkpoints of 4/9 atoms resumed 5/9 in a second Python process, no duplicate activations. Fourteen synthetic contract checks cover consent, origin, evidence, type, unknown operation, cycle/missing dependency, hop cap, deny/unknown, tie and no train/holdout overlap.

Resource measurement on isolated Windows CPU affinity one core: training ~0.448 s; initial phase wall~1.128 s CPU~0.625 s, RSS start/end ~26.6/29.8 MB; continuation wall~0.198 s CPU~0.016 s, RSS ~26.0/28.9 MB. Descriptive timings only; no external task, model inference or runtime LLM token. Real archived dashboard rendered 9 role panels, three arms and nine actual cross-role trace atoms. It is a static evidence replay, not installed Orb/live neural telemetry.

## Source and tests

`microflow_engine.py`, `microflow_fixtures.py` and `test_microflow_contract.py` are own synthetic contracts and fixed prereg fixtures. `microflow_report.py` renders a compatible archived proof as static HTML. Private execution DB, trained weights, raw per-role holdout/trace and screenshot stay local; no original NERAEL brain/catalog or external source bytes are included. Do not retune or rerun this holdout to obtain a favorable result. Future R12 scaling/technical catalog and actual native factory integration remain separate review gates.
