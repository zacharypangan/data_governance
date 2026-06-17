# Phase 3 Registry and Dashboard Prototype

Phase 3 makes governed packages searchable without introducing a full web stack. The prototype generates a CSV registry, SQLite registry, and static HTML dashboard from package metadata.

## What It Builds

Run:

```bash
python3 scripts/build_registry.py
```

Default output:

```text
registry/generated/
  dataset_registry.csv
  dataset_registry.sqlite
  dashboard.html
```

The output directory is ignored by Git because it may include local pilot package metadata under `data/`.

## Inputs

By default, the generator scans:

- `examples/*`
- `data/pilots/*`

Only folders containing `metadata/dataset_intake.yaml` are included.

## Registry Fields

The registry summarizes:

- dataset ID, name, title, owner, data manager, version, status, and access level
- package path and whether the package is local-only
- source basis, format, system destination, and quality notes
- temporal and spatial applicability and record counts
- quality status
- resource count and resource names from `datapackage.json`
- transformation count

## Dashboard Use

Open `registry/generated/dashboard.html` in a browser after generation. The dashboard supports search plus filters for owner, status, access level, destination, and local/example package type.

This is a prototype. Keep the generator simple until the Phase 2 pilot metadata stabilizes.
