#!/usr/bin/env python3
"""Validate a governed dataset package using Python standard library only."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_DIRS = ("raw", "working", "derived", "metadata", "scripts", "outputs")
REQUIRED_METADATA_FILES = (
    "dataset_intake.yaml",
    "temporal_fields.yaml",
    "spatial_fields.yaml",
    "transformation_log.md",
    "quality_report.md",
    "datapackage.json",
)
REQUIRED_INTAKE_FIELDS = (
    "dataset_id",
    "dataset_name",
    "title",
    "owner",
    "data_manager",
    "date_received",
    "version",
    "status",
    "format",
    "source_basis",
    "system_destination",
    "quality_notes",
    "access_level",
)
ALLOWED_APPLICABILITY = {"present", "none", "needs_review"}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 scripts/validate_package.py <dataset_package>")
        return 2

    package = Path(argv[1]).expanduser().resolve()
    repo_root = Path(__file__).resolve().parents[1]
    errors: list[str] = []
    warnings: list[str] = []

    if not package.exists():
        errors.append(f"Package does not exist: {package}")
        return report(errors, warnings)

    check_structure(package, errors)
    vocabs = load_vocabularies(repo_root / "vocab", errors)

    metadata_dir = package / "metadata"
    intake_path = metadata_dir / "dataset_intake.yaml"
    temporal_path = metadata_dir / "temporal_fields.yaml"
    spatial_path = metadata_dir / "spatial_fields.yaml"
    transformation_path = metadata_dir / "transformation_log.md"
    quality_path = metadata_dir / "quality_report.md"
    datapackage_path = metadata_dir / "datapackage.json"

    if intake_path.exists():
        intake = parse_simple_yaml(intake_path, errors)
        check_intake(intake, vocabs, errors)

    if temporal_path.exists():
        temporal = parse_simple_yaml(temporal_path, errors)
        check_temporal(temporal, vocabs, errors)

    if spatial_path.exists():
        spatial = parse_simple_yaml(spatial_path, errors)
        check_spatial(spatial, vocabs, errors)

    if transformation_path.exists():
        check_transformation_log(transformation_path, vocabs, errors, warnings)

    if quality_path.exists():
        check_nonempty_text(quality_path, "quality report", errors)

    if datapackage_path.exists():
        check_datapackage(datapackage_path, errors, warnings)

    return report(errors, warnings)


def check_structure(package: Path, errors: list[str]) -> None:
    for dirname in REQUIRED_DIRS:
        if not (package / dirname).is_dir():
            errors.append(f"Missing required directory: {dirname}/")

    metadata_dir = package / "metadata"
    for filename in REQUIRED_METADATA_FILES:
        if not (metadata_dir / filename).is_file():
            errors.append(f"Missing required metadata file: metadata/{filename}")


def load_vocabularies(vocab_dir: Path, errors: list[str]) -> dict[str, set[str]]:
    vocabs: dict[str, set[str]] = {}
    for path in sorted(vocab_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid vocabulary JSON in {path.name}: {exc}")
            continue
        values = data.get("values", [])
        if not isinstance(values, list):
            errors.append(f"Vocabulary {path.name} must contain a values list.")
            continue
        ids = {str(item.get("id", "")).strip() for item in values if isinstance(item, dict)}
        vocabs[data.get("name", path.stem)] = {value for value in ids if value}
    return vocabs


def parse_simple_yaml(path: Path, errors: list[str]) -> dict[str, Any]:
    """Parse the small YAML subset used by this repo's templates.

    Supported shapes:
    - top-level `key: value`
    - top-level `records:` followed by list items of dictionaries
    """
    data: dict[str, Any] = {}
    current_list: list[Any] | None = None
    current_item: dict[str, str] | None = None

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        errors.append(f"Could not read {path}: {exc}")
        return data

    for number, raw_line in enumerate(lines, start=1):
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()

        if indent == 0 and line.endswith(":") and not line.startswith("- "):
            key = line[:-1].strip()
            data[key] = []
            current_list = data[key]
            current_item = None
            continue

        if line.startswith("- "):
            if current_list is None:
                errors.append(f"{path}:{number}: list item without parent key")
                continue
            item_text = line[2:].strip()
            if ":" in item_text:
                key, value = split_yaml_pair(item_text)
                current_item = {key: value}
                current_list.append(current_item)
            else:
                current_item = None
                current_list.append(item_text)
            continue

        if indent > 0 and current_item is not None and ":" in line:
            key, value = split_yaml_pair(line)
            current_item[key] = value
            continue

        if indent == 0 and ":" in line:
            key, value = split_yaml_pair(line)
            data[key] = value
            current_list = None
            current_item = None
            continue

        errors.append(f"{path}:{number}: unsupported YAML line: {raw_line}")

    return data


def split_yaml_pair(text: str) -> tuple[str, str]:
    key, value = text.split(":", 1)
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return key.strip(), value


def check_intake(intake: dict[str, Any], vocabs: dict[str, set[str]], errors: list[str]) -> None:
    for field in REQUIRED_INTAKE_FIELDS:
        if not str(intake.get(field, "")).strip():
            errors.append(f"dataset_intake.yaml missing required field: {field}")

    check_vocab_value(
        "dataset_intake.yaml",
        "status",
        str(intake.get("status", "")),
        vocabs.get("dataset_status", set()),
        errors,
    )
    check_vocab_value(
        "dataset_intake.yaml",
        "access_level",
        str(intake.get("access_level", "")),
        vocabs.get("access_level", set()),
        errors,
    )


def check_temporal(temporal: dict[str, Any], vocabs: dict[str, set[str]], errors: list[str]) -> None:
    applicability = str(temporal.get("applicability", "present")).strip() or "present"
    check_applicability("temporal_fields.yaml", applicability, errors)

    records = temporal.get("records", [])
    if not isinstance(records, list) or not records:
        if applicability == "present":
            errors.append("temporal_fields.yaml must contain at least one record when applicability is present.")
        return

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            errors.append(f"temporal_fields.yaml record {index} must be a mapping.")
            continue
        for field in ("time_id", "linked_record_id", "time_type", "time_attribute", "time_source"):
            if not str(record.get(field, "")).strip():
                errors.append(f"temporal_fields.yaml record {index} missing required field: {field}")
        check_vocab_value(
            f"temporal_fields.yaml record {index}",
            "time_type",
            str(record.get("time_type", "")),
            vocabs.get("time_type", set()),
            errors,
        )
        check_vocab_value(
            f"temporal_fields.yaml record {index}",
            "time_attribute",
            str(record.get("time_attribute", "")),
            vocabs.get("time_attribute", set()),
            errors,
        )


def check_spatial(spatial: dict[str, Any], vocabs: dict[str, set[str]], errors: list[str]) -> None:
    applicability = str(spatial.get("applicability", "present")).strip() or "present"
    check_applicability("spatial_fields.yaml", applicability, errors)

    records = spatial.get("records", [])
    if not isinstance(records, list) or not records:
        if applicability == "present":
            errors.append("spatial_fields.yaml must contain at least one record when applicability is present.")
        return

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            errors.append(f"spatial_fields.yaml record {index} must be a mapping.")
            continue
        for field in ("place_id", "linked_record_id", "place_type", "coordinate_basis", "place_source"):
            if not str(record.get(field, "")).strip():
                errors.append(f"spatial_fields.yaml record {index} missing required field: {field}")
        check_vocab_value(
            f"spatial_fields.yaml record {index}",
            "place_type",
            str(record.get("place_type", "")),
            vocabs.get("place_type", set()),
            errors,
        )
        check_vocab_value(
            f"spatial_fields.yaml record {index}",
            "coordinate_basis",
            str(record.get("coordinate_basis", "")),
            vocabs.get("coordinate_basis", set()),
            errors,
        )


def check_transformation_log(
    path: Path,
    vocabs: dict[str, set[str]],
    errors: list[str],
    warnings: list[str],
) -> None:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        errors.append("transformation_log.md is empty.")
        return
    if "TRANSFORM-" not in text:
        errors.append("transformation_log.md must include at least one TRANSFORM-* entry.")

    allowed_types = vocabs.get("transformation_type", set())
    allowed_status = vocabs.get("validation_status", set())
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- Transformation type:"):
            value = stripped.split(":", 1)[1].strip()
            check_vocab_value("transformation_log.md", "Transformation type", value, allowed_types, errors)
        elif stripped.startswith("- Validation status:"):
            value = stripped.split(":", 1)[1].strip()
            check_vocab_value("transformation_log.md", "Validation status", value, allowed_status, errors)

    if "- Transformation type:" not in text:
        warnings.append("transformation_log.md has no explicit Transformation type lines.")
    if "- Validation status:" not in text:
        warnings.append("transformation_log.md has no explicit Validation status lines.")


def check_nonempty_text(path: Path, label: str, errors: list[str]) -> None:
    if not path.read_text(encoding="utf-8").strip():
        errors.append(f"{label} is empty: {path}")


def check_datapackage(path: Path, errors: list[str], warnings: list[str]) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid datapackage.json: {exc}")
        return

    for field in ("name", "title", "version", "resources"):
        if field not in data:
            errors.append(f"datapackage.json missing required field for this project: {field}")

    resources = data.get("resources", [])
    if not isinstance(resources, list) or not resources:
        errors.append("datapackage.json resources must be a non-empty list.")
        return

    for index, resource in enumerate(resources, start=1):
        if not isinstance(resource, dict):
            errors.append(f"datapackage.json resource {index} must be an object.")
            continue
        resource_path = str(resource.get("path", "")).strip()
        if not resource_path:
            errors.append(f"datapackage.json resource {index} missing path.")
            continue
        resolved = (path.parent / resource_path).resolve()
        if not resolved.exists():
            warnings.append(f"datapackage.json resource path does not exist yet: {resource_path}")


def check_vocab_value(
    source: str,
    field: str,
    value: str,
    allowed: set[str],
    errors: list[str],
) -> None:
    if not value:
        return
    if allowed and value not in allowed:
        allowed_text = ", ".join(sorted(allowed))
        errors.append(f"{source} has invalid {field}: {value}. Allowed: {allowed_text}")


def check_applicability(source: str, value: str, errors: list[str]) -> None:
    if value not in ALLOWED_APPLICABILITY:
        allowed_text = ", ".join(sorted(ALLOWED_APPLICABILITY))
        errors.append(f"{source} has invalid applicability: {value}. Allowed: {allowed_text}")


def report(errors: list[str], warnings: list[str]) -> int:
    for warning in warnings:
        print(f"WARNING: {warning}")

    if errors:
        print("Package validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("Package validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
