# Data workspace

Phase 1 stores permitted originals and sanitized snapshots in `raw/objects/`, versioned extractions in `extracted/`, and source provenance in `manifests/`. Use `reports/` for the inventory, coverage, gaps and manual scan review, and `logs/` for collection runs. Git ignores the contents of these directories.

See [the Phase 1 report](../docs/phases/PHASE_1_REPORT.md) for acceptance status and [the collection guide](../docs/specifications/collection.md) for verified commands.

Phase 2 keeps the prepared snapshot and resumable embedding cache under `processed/knowledge`, and pinned model files under `processed/model-cache`. Keep both private. The [Phase 2 execution guide](../docs/phases/PHASE_2_REPORT.md#reproduce-verify-and-update) describes the source audit, local processing and PostgreSQL load.
