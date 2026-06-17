# Registry Outputs

Generated registry files are written to `registry/generated/` and ignored by Git.

Build the current local registry with:

```bash
python3 scripts/build_registry.py
```

The generator writes:

- `dataset_registry.csv`
- `dataset_registry.sqlite`
- `dashboard.html`

The generated files may include local pilot package paths and project-internal metadata, so review them before sharing outside the project.
