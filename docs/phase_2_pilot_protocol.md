# Phase 2 Pilot Protocol

Phase 2 applies the governance kit to real project workbooks without committing raw research data. Pilot packages live under `data/`, which is ignored by Git by default.

## Local Pilot Packages

Create each pilot as a governed package:

```text
data/pilots/<pilot_name>/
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

Raw files should be copied into `raw/` and preserved unchanged. `working/`, `derived/`, and `outputs/` may start empty except for README notes until cleaning, conversion, or analysis begins.

## Metadata Rules

- `dataset_intake.yaml` records owner, status, source basis, expected destination, access level, and known risks.
- `temporal_fields.yaml` uses `applicability: present`, `none`, or `needs_review`.
- `spatial_fields.yaml` uses `applicability: present`, `none`, or `needs_review`.
- When applicability is `present`, every listed time/place record must use controlled vocabulary values.
- `transformation_log.md` records intake copying as the first transformation, then later joins, cleaning, conversion, export, AI-assisted enrichment, or analysis.
- `quality_report.md` should state what blocks import, analysis, archive, or public sharing.

## Phase 2 Acceptance Checklist

- Each pilot package validates locally with `scripts/validate_package.py`.
- Each pilot has an owner, data manager, current version, status, and access level.
- Every known time field has a `time_type` and `time_attribute`, or is explicitly marked `needs_review`.
- Every known place field has a `place_type` and `coordinate_basis`, or is explicitly marked `needs_review`.
- Derived outputs cite the input file version and transformation notes before being reused.
- No real raw data or generated research outputs are staged for Git.

## Current Candidate Pilots

- `fish_forms_20260620`: linguistic fish-term workbook with form, language, parameter, and documented-time fields.
- `geraghty_map_data_20260626`: Geraghty map data with documented date and site coordinate fields.
- `fiji_map_folders_260226`: Fiji map-folder workbooks with village/communalect coordinates and map columns.
