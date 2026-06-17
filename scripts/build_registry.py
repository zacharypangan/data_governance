#!/usr/bin/env python3
"""Build CSV, SQLite, and HTML registry outputs from governed packages."""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from validate_package import parse_simple_yaml


REGISTRY_FIELDS = (
    "dataset_id",
    "dataset_name",
    "title",
    "owner",
    "data_manager",
    "date_received",
    "version",
    "status",
    "access_level",
    "format",
    "system_destination",
    "quality_status",
    "temporal_applicability",
    "temporal_record_count",
    "spatial_applicability",
    "spatial_record_count",
    "transformation_count",
    "resource_count",
    "resource_names",
    "package_path",
    "package_scope",
    "source_basis",
    "quality_notes",
)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Build a local dataset registry from package metadata.")
    parser.add_argument(
        "packages",
        nargs="*",
        help="Optional package paths. Defaults to examples/* and data/pilots/*.",
    )
    parser.add_argument(
        "--out-dir",
        default="registry/generated",
        help="Output directory for CSV, SQLite, and HTML files.",
    )
    parser.add_argument(
        "--example-only",
        action="store_true",
        help="Scan examples only and skip local data/pilots packages.",
    )
    args = parser.parse_args(argv[1:])

    repo_root = Path(__file__).resolve().parents[1]
    package_paths = [Path(p) for p in args.packages] if args.packages else discover_packages(repo_root, args.example_only)
    errors: list[str] = []
    rows = [build_row(repo_root, path, errors) for path in package_paths]
    rows = [row for row in rows if row]

    if errors:
        print("Registry build failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(out_dir / "dataset_registry.csv", rows)
    write_sqlite(out_dir / "dataset_registry.sqlite", rows)
    write_dashboard(out_dir / "dashboard.html", rows)

    print(f"Registry rows: {len(rows)}")
    print(f"Wrote: {relative(repo_root, out_dir / 'dataset_registry.csv')}")
    print(f"Wrote: {relative(repo_root, out_dir / 'dataset_registry.sqlite')}")
    print(f"Wrote: {relative(repo_root, out_dir / 'dashboard.html')}")
    return 0


def discover_packages(repo_root: Path, example_only: bool) -> list[Path]:
    roots = [repo_root / "examples"]
    if not example_only:
        roots.append(repo_root / "data" / "pilots")

    packages: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        for child in sorted(root.iterdir()):
            if (child / "metadata" / "dataset_intake.yaml").is_file():
                packages.append(child)
    return packages


def build_row(repo_root: Path, package: Path, errors: list[str]) -> dict[str, Any] | None:
    package = package.resolve()
    metadata = package / "metadata"
    if not metadata.is_dir():
        errors.append(f"Missing metadata directory: {relative(repo_root, package)}")
        return None

    intake = read_yaml(metadata / "dataset_intake.yaml", errors)
    temporal = read_yaml(metadata / "temporal_fields.yaml", errors)
    spatial = read_yaml(metadata / "spatial_fields.yaml", errors)
    datapackage = read_json(metadata / "datapackage.json", errors)
    quality_text = read_text(metadata / "quality_report.md")
    transform_text = read_text(metadata / "transformation_log.md")

    resource_names = []
    resources = datapackage.get("resources", []) if isinstance(datapackage, dict) else []
    if isinstance(resources, list):
        resource_names = [
            str(resource.get("name", "")).strip()
            for resource in resources
            if isinstance(resource, dict) and str(resource.get("name", "")).strip()
        ]

    package_scope = "local" if relative(repo_root, package).startswith("data/") else "example"
    row = {
        "dataset_id": value(intake, "dataset_id"),
        "dataset_name": value(intake, "dataset_name"),
        "title": value(intake, "title"),
        "owner": value(intake, "owner"),
        "data_manager": value(intake, "data_manager"),
        "date_received": value(intake, "date_received"),
        "version": value(intake, "version"),
        "status": value(intake, "status"),
        "access_level": value(intake, "access_level"),
        "format": value(intake, "format"),
        "system_destination": value(intake, "system_destination"),
        "quality_status": extract_markdown_field(quality_text, "Quality status"),
        "temporal_applicability": value(temporal, "applicability", default="present"),
        "temporal_record_count": count_records(temporal),
        "spatial_applicability": value(spatial, "applicability", default="present"),
        "spatial_record_count": count_records(spatial),
        "transformation_count": len(re.findall(r"^##\s+TRANSFORM-", transform_text, re.MULTILINE)),
        "resource_count": len(resource_names),
        "resource_names": "; ".join(resource_names),
        "package_path": relative(repo_root, package),
        "package_scope": package_scope,
        "source_basis": value(intake, "source_basis"),
        "quality_notes": value(intake, "quality_notes"),
    }
    return row


def read_yaml(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.is_file():
        errors.append(f"Missing metadata file: {path}")
        return {}
    parse_errors: list[str] = []
    data = parse_simple_yaml(path, parse_errors)
    errors.extend(parse_errors)
    return data


def read_json(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.is_file():
        errors.append(f"Missing metadata file: {path}")
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path}: {exc}")
        return {}


def read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def value(data: dict[str, Any], key: str, default: str = "") -> str:
    return str(data.get(key, default)).strip()


def count_records(data: dict[str, Any]) -> int:
    records = data.get("records", [])
    return len(records) if isinstance(records, list) else 0


def extract_markdown_field(text: str, label: str) -> str:
    pattern = re.compile(rf"^\s*-\s*{re.escape(label)}:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REGISTRY_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_sqlite(path: Path, rows: list[dict[str, Any]]) -> None:
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE IF EXISTS dataset_registry")
        columns = ", ".join(f"{field} TEXT" for field in REGISTRY_FIELDS)
        connection.execute(f"CREATE TABLE dataset_registry ({columns})")
        placeholders = ", ".join("?" for _ in REGISTRY_FIELDS)
        connection.executemany(
            f"INSERT INTO dataset_registry VALUES ({placeholders})",
            [[str(row.get(field, "")) for field in REGISTRY_FIELDS] for row in rows],
        )
        connection.execute("CREATE INDEX idx_dataset_registry_status ON dataset_registry(status)")
        connection.execute("CREATE INDEX idx_dataset_registry_owner ON dataset_registry(owner)")
        connection.execute("CREATE INDEX idx_dataset_registry_access ON dataset_registry(access_level)")


def write_dashboard(path: Path, rows: list[dict[str, Any]]) -> None:
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    rows_json = json.dumps(rows, ensure_ascii=True)
    totals = {
        "datasets": len(rows),
        "local": sum(1 for row in rows if row["package_scope"] == "local"),
        "in_review": sum(1 for row in rows if row["status"] == "in_review"),
        "restricted": sum(1 for row in rows if row["access_level"] in {"restricted", "permission_required", "embargoed"}),
    }

    path.write_text(
        f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Dataset Registry Dashboard</title>
  <style>
    :root {{
      --ink: #172026;
      --muted: #5f6b74;
      --line: #d8dee4;
      --panel: #f7f9fb;
      --accent: #0f766e;
      --accent-2: #7c2d12;
      --focus: #2563eb;
      --white: #ffffff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      color: var(--ink);
      background: var(--white);
      line-height: 1.45;
    }}
    header {{
      padding: 28px 32px 18px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 28px;
      font-weight: 700;
      letter-spacing: 0;
    }}
    .meta {{
      margin: 0;
      color: var(--muted);
      font-size: 14px;
    }}
    main {{
      padding: 24px 32px 36px;
      max-width: 1400px;
      margin: 0 auto;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(4, minmax(150px, 1fr));
      gap: 12px;
      margin-bottom: 20px;
    }}
    .metric {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px 16px;
      background: var(--white);
    }}
    .metric span {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
    }}
    .metric strong {{
      display: block;
      font-size: 26px;
      margin-top: 4px;
    }}
    .filters {{
      display: grid;
      grid-template-columns: minmax(220px, 2fr) repeat(5, minmax(150px, 1fr));
      gap: 10px;
      align-items: end;
      margin-bottom: 16px;
    }}
    label {{
      display: grid;
      gap: 4px;
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
    }}
    input, select {{
      width: 100%;
      min-height: 38px;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 8px 10px;
      color: var(--ink);
      background: var(--white);
      font-size: 14px;
    }}
    input:focus, select:focus {{
      outline: 2px solid var(--focus);
      outline-offset: 1px;
    }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 8px;
    }}
    table {{
      width: 100%;
      min-width: 1100px;
      border-collapse: collapse;
      background: var(--white);
    }}
    th, td {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      vertical-align: top;
      text-align: left;
      font-size: 13px;
    }}
    th {{
      position: sticky;
      top: 0;
      z-index: 1;
      background: #edf2f7;
      color: #334155;
      font-size: 12px;
      text-transform: uppercase;
    }}
    tr:last-child td {{ border-bottom: 0; }}
    .status {{
      display: inline-block;
      border-radius: 999px;
      padding: 3px 8px;
      background: #e6f4f1;
      color: var(--accent);
      font-weight: 700;
      white-space: nowrap;
    }}
    .scope {{
      color: var(--accent-2);
      font-weight: 700;
      white-space: nowrap;
    }}
    .empty {{
      padding: 24px;
      color: var(--muted);
      text-align: center;
    }}
    @media (max-width: 900px) {{
      header, main {{ padding-left: 18px; padding-right: 18px; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(140px, 1fr)); }}
      .filters {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Dataset Registry Dashboard</h1>
    <p class="meta">Generated {html.escape(generated_at)} from governed package metadata.</p>
  </header>
  <main>
    <section class="metrics" aria-label="Registry summary">
      <div class="metric"><span>Total datasets</span><strong>{totals["datasets"]}</strong></div>
      <div class="metric"><span>Local pilots</span><strong>{totals["local"]}</strong></div>
      <div class="metric"><span>In review</span><strong>{totals["in_review"]}</strong></div>
      <div class="metric"><span>Restricted flags</span><strong>{totals["restricted"]}</strong></div>
    </section>
    <section class="filters" aria-label="Registry filters">
      <label>Search<input id="search" type="search" placeholder="Dataset, owner, destination, notes"></label>
      <label>Owner<select id="owner"></select></label>
      <label>Status<select id="status"></select></label>
      <label>Access<select id="access"></select></label>
      <label>Destination<select id="destination"></select></label>
      <label>Scope<select id="scope"></select></label>
    </section>
    <section class="table-wrap" aria-label="Dataset registry table">
      <table>
        <thead>
          <tr>
            <th>Dataset</th>
            <th>Owner</th>
            <th>Status</th>
            <th>Access</th>
            <th>Destination</th>
            <th>Time</th>
            <th>Place</th>
            <th>Resources</th>
            <th>Path</th>
            <th>Quality Notes</th>
          </tr>
        </thead>
        <tbody id="rows"></tbody>
      </table>
      <div id="empty" class="empty" hidden>No datasets match the current filters.</div>
    </section>
  </main>
  <script>
    const rows = {rows_json};
    const filters = {{
      search: document.getElementById("search"),
      owner: document.getElementById("owner"),
      status: document.getElementById("status"),
      access: document.getElementById("access"),
      destination: document.getElementById("destination"),
      scope: document.getElementById("scope")
    }};
    const tbody = document.getElementById("rows");
    const empty = document.getElementById("empty");

    function text(value) {{
      return value == null ? "" : String(value);
    }}

    function fillSelect(select, values) {{
      select.innerHTML = "";
      const all = document.createElement("option");
      all.value = "";
      all.textContent = "All";
      select.appendChild(all);
      [...new Set(values.filter(Boolean))].sort().forEach(value => {{
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        select.appendChild(option);
      }});
    }}

    function matches(row) {{
      const haystack = Object.values(row).map(text).join(" ").toLowerCase();
      const query = filters.search.value.trim().toLowerCase();
      if (query && !haystack.includes(query)) return false;
      if (filters.owner.value && row.owner !== filters.owner.value) return false;
      if (filters.status.value && row.status !== filters.status.value) return false;
      if (filters.access.value && row.access_level !== filters.access.value) return false;
      if (filters.destination.value && row.system_destination !== filters.destination.value) return false;
      if (filters.scope.value && row.package_scope !== filters.scope.value) return false;
      return true;
    }}

    function render() {{
      const visible = rows.filter(matches);
      tbody.innerHTML = "";
      empty.hidden = visible.length !== 0;
      visible.forEach(row => {{
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td><strong>${{escapeHtml(row.title || row.dataset_name)}}</strong><br>${{escapeHtml(row.dataset_id)}}</td>
          <td>${{escapeHtml(row.owner)}}<br><small>${{escapeHtml(row.data_manager)}}</small></td>
          <td><span class="status">${{escapeHtml(row.status)}}</span><br><small>Quality: ${{escapeHtml(row.quality_status)}}</small></td>
          <td>${{escapeHtml(row.access_level)}}</td>
          <td>${{escapeHtml(row.system_destination)}}</td>
          <td>${{escapeHtml(row.temporal_applicability)}} (${{escapeHtml(row.temporal_record_count)}})</td>
          <td>${{escapeHtml(row.spatial_applicability)}} (${{escapeHtml(row.spatial_record_count)}})</td>
          <td>${{escapeHtml(row.resource_count)}}<br><small>${{escapeHtml(row.resource_names)}}</small></td>
          <td><span class="scope">${{escapeHtml(row.package_scope)}}</span><br><small>${{escapeHtml(row.package_path)}}</small></td>
          <td>${{escapeHtml(row.quality_notes)}}</td>`;
        tbody.appendChild(tr);
      }});
    }}

    function escapeHtml(value) {{
      return text(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }}

    fillSelect(filters.owner, rows.map(row => row.owner));
    fillSelect(filters.status, rows.map(row => row.status));
    fillSelect(filters.access, rows.map(row => row.access_level));
    fillSelect(filters.destination, rows.map(row => row.system_destination));
    fillSelect(filters.scope, rows.map(row => row.package_scope));
    Object.values(filters).forEach(control => control.addEventListener("input", render));
    render();
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )


def relative(repo_root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
