# Phase 2 Pilot Status

Phase 2 has begun with local governed pilot packages under `data/pilots/`. These packages are ignored by Git because they contain real project workbooks.

## Local Packages Prepared

| Pilot package | Local path | Source workbook(s) | Initial status |
| --- | --- | --- | --- |
| Fish forms workbook | `data/pilots/fish_forms_20260620` | `FishForms for 20260620.xlsx` | Validated; in review |
| Geraghty map data | `data/pilots/geraghty_map_data_20260626` | `MapDataGeraghty 20260626.xlsx` | Validated; in review |
| Fiji map folders | `data/pilots/fiji_map_folders_260226` | `fiji_data_folder06_260226.xlsx`; `fiji_data_folder07_260226.xlsx` | Validated; in review |

## Verification Commands

```bash
python3 scripts/validate_package.py examples/kikusawa_fiji_fish_example
python3 scripts/validate_package.py data/pilots/fish_forms_20260620
python3 scripts/validate_package.py data/pilots/geraghty_map_data_20260626
python3 scripts/validate_package.py data/pilots/fiji_map_folders_260226
```

Each command should return:

```text
Package validation passed.
```

## Open Review Items

- Confirm dataset owners and whether Kikusawa-sensei should be listed for all three pilots.
- Confirm whether the file-name dates are source/version dates, receipt dates, or export dates.
- Normalize row-level temporal fields before import, visualization, or archive work.
- Confirm coordinate basis, CRS, and uncertainty for all spatial fields.
- Decide whether FishForms and Geraghty map data remain separate pilots or become linked modules in one governed dataset.
- Record any AI-assisted extraction, joining, labeling, translation, or inference before derived outputs are reused.

## Git Boundary

The Phase 2 protocol, status note, validator updates, templates, and vocabularies are Git-tracked. The real pilot workbooks and local package metadata under `data/` are not tracked and should remain local unless explicitly approved for release.
