# BIM safe sidecar R6 hook for MOTRIZ R4

The active R6 sidecar imports the separately protected project_manager_watch_safe module, not the ordinary package watcher. This tiny overlay hooks the same metadata-only BIM adapter from commit 734b01ba1a8117b16d7935f8dea5fd96a7ae3e5a, keeping existing R6 cycle transitions and safety conditions intact. No live update. Operator authorization registry and installed native R4 capability remain required. Legacy project monitoring continues even if the new bounded hook encounters a native/journal error. No action on LOTE50.

Exact preimage and after hashes are in the manifest. 3,564 synthetic old/new equivalence cases on the original next_state function and 6 isolated hook/guard cases; original next_state and fingerprint ASTs unchanged. Prior 17 native HTTP adapter, 59 baseline, 2 launcher cases also passed; we did not rerun 11 million prior families. The existing sidecar imports modules in its process; a normal, separately authorized sidecar restart/reload may be necessary after applying this update. Do not restart the mining worker. This is an overlay candidate, not main or a runtime installation, and no private objectives or grants are included.

Run the fixture using trusted Python from the candidate folder:
`python -B test_bim_r4_safe_hook.py project_manager_watch_safe.base.py project_manager_watch_safe.py`
