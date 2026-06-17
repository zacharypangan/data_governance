# Spatiotemporal Linguistics Data Governance Kit

This private project repository turns the conceptual data governance plan into a lightweight, Git-trackable working kit. It gives researchers and data managers a common way to register datasets, preserve raw files, describe temporal and spatial fields, document transformations, and validate package completeness before import, analysis, or archiving.

The operational rule is simple: flexible research inputs are allowed, but every dataset receives a small governance wrapper before it is treated as current project data.

## Repository Contents

- `docs/` keeps the conceptual plan and implementation roadmap.
- `templates/` contains reusable metadata, logging, and Data Package templates.
- `vocab/` contains controlled values used by the templates and validator.
- `examples/` contains synthetic package examples only.
- `scripts/validate_package.py` checks package completeness and vocabulary use with Python standard library only.
- `data/` is reserved for local pilot packages and is ignored by Git by default.

## First-Month Workflow

1. Copy the package structure from `examples/kikusawa_fiji_fish_example/` into `data/<dataset_name>/`.
2. Put real submitted files under `data/<dataset_name>/raw/`. Do not commit real raw files.
3. Fill in `metadata/dataset_intake.yaml`.
4. Record time values in `metadata/temporal_fields.yaml` and place values in `metadata/spatial_fields.yaml`.
5. Log cleaning, joins, conversions, AI-assisted work, and exports in `metadata/transformation_log.md`.
6. Run validation:

```bash
python3 scripts/validate_package.py examples/kikusawa_fiji_fish_example
```

For local pilot data, run:

```bash
python3 scripts/validate_package.py data/<dataset_name>
```

## Phase 2 Pilot Workflow

Phase 2 pilot packages should live under ignored local paths such as `data/pilots/<pilot_name>/`. Use `docs/phase_2_pilot_protocol.md` for the package checklist, and keep real raw files out of Git.

Current local pilot status is summarized in `docs/phase_2_pilot_status.md`.

## Phase 3 Registry Prototype

Build a searchable local registry and static dashboard with:

```bash
python3 scripts/build_registry.py
```

The generated CSV, SQLite database, and HTML dashboard are written to ignored local files under `registry/generated/`. See `docs/phase_3_registry_dashboard.md`.

## Package Convention

Each governed dataset package should use this structure:

```text
dataset_name/
  raw/
  working/
  derived/
  metadata/
    dataset_intake.yaml
    datapackage.json
    temporal_fields.yaml
    spatial_fields.yaml
    transformation_log.md
    quality_report.md
  scripts/
  outputs/
```

Raw files are preserved unchanged. Working and derived files may change, but each meaningful change should have a transformation log entry.

## Current MVP Boundary

This repository is a governance kit, not yet a dashboard or long-term archive. The initial goal is to make dataset intake, version status, time/place typing, transformation history, quality status, and access review consistent enough to support later automation.
