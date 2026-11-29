# Raw input

Files in this folder are provider downloads. Do not edit them in place. Do not commit them.

Save each required download under the `expected_filename` in `config/sources.json`, then set that source's `download_date`. Cleaning belongs in `scripts/pipeline/clean_data.py` and writes to `cleaned/`.
