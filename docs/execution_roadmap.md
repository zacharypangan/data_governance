# Execution Roadmap

This roadmap translates the conceptual governance plan into a staged implementation path that can be managed in Git.

## Phase 1: Governance Kit and Templates

Goal: make the governance wrapper concrete and usable before building infrastructure.

Deliverables:

- Git repository scaffold.
- Dataset package convention.
- Intake, temporal, spatial, transformation, quality, and Data Package templates.
- Controlled vocabularies.
- Synthetic example package.
- Dependency-free validation script.

Acceptance criteria:

- A contributor can create a package by copying the example.
- The example validates successfully.
- Real raw data is ignored by default.
- Required metadata and controlled values are explicit.

## Phase 2: Governed Pilot Datasets

Goal: test the governance kit on real project workflows without committing private data.

Pilot candidates:

- ACD fish data.
- Geraghty/Fiji fish data.
- Watanabe QGIS/tapa data.
- Repository/workbench data.

Deliverables:

- Local packages under `data/`.
- Completed intake records.
- Time/place field inventories.
- Transformation logs for joins, conversions, AI-assisted enrichment, and exports.
- Quality reports listing missing concepts, unmatched IDs, uncertain dates, proxy values, and access concerns.

Acceptance criteria:

- Each pilot has an owner, current version, access level, and status.
- Each time field has a `time_type` and `time_attribute`.
- Each place field has a `place_type` and `coordinate_basis`.
- Each derived file links back to source input and transformation notes.

## Phase 3: Registry and Dashboard Prototype

Goal: make governed datasets searchable and easier to manage.

Recommended path:

- Start with a CSV or SQLite registry generated from package metadata.
- Use Datasette or a simple Streamlit prototype for browsing.
- Add filters for owner, status, access level, system destination, time fields, location fields, and quality status.
- Defer FastAPI, Supabase, or Next.js until pilot workflows prove the needed data model.

Acceptance criteria:

- Project members can find the current file/package.
- Deprecated and provisional records are visible.
- Quality issues and missing approvals are easy to identify.
- Export readiness can be reviewed from one place.

## Phase 4: Modular Expansion and Archive/Export Workflows

Goal: add modules only where the pilots show real need.

Likely modules:

- CLDF export module.
- GeoJSON/QGIS export module.
- Relation-table manager.
- Image/media metadata module.
- AI-use log and validation module.
- Analysis-output registry.
- Archive package builder.

Acceptance criteria:

- Export packages cite input dataset versions and parameters.
- Archive-ready packages include rights/access review.
- Analysis outputs can be traced back to inputs.
- Public or deposited packages use stable identifiers and release metadata.
