# Local Data Area

Use this directory for local pilot dataset packages. Its contents are ignored by Git by default so real raw data, working files, images, and generated outputs do not accidentally enter version control.

To start a pilot package:

```bash
cp -R ../examples/kikusawa_fiji_fish_example ./my_dataset_name
```

Then replace the synthetic files with real local files and run:

```bash
python3 ../scripts/validate_package.py my_dataset_name
```
