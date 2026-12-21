# Lesson image inventory

Use `scripts/inventory_sources.py` against a new lesson manifest and only the image files supplied for that lesson:

```bash
python3 scripts/inventory_sources.py sessions/fr-lesson-17/manifest.json input/fr-lesson-17 \
  --output-dir sessions/fr-lesson-17/inventories
```

The tool accepts PNG, JPEG, WebP, BMP, TIFF, and GIF files or directories. It reads source bytes, hashes each image, records absolute path, stable ID, file size and media type, and reads pixel dimensions from supported headers where possible. Exact duplicate bytes are flagged while each distinct filename remains a separate source record. Numbered filename gaps and explicitly supplied filename order mismatches are reported as hints. They are not treated as printed textbook page numbers.

`printed_page` remains null and `printed_page_status` is `not_inspected` until a person or vision-capable stage inspects the page. Record those observations in a JSON file keyed by each source ID, then rerun inventory with `--inspection-json <file>`. Each result records printed page separately from filename/order, readability state and optional inspection notes. An observed nonascending printed-page sequence adds a page-order flag. The inventory cannot determine a missing textbook page from a filename alone. Unsupported/unreadable headers are flagged for review; no image is repaired or modified.

Each run writes a fresh `source-inventory.vN.json`, validates it against `schemas/source-inventory.schema.json`, and records the source fingerprints and inventory artifact in the workflow manifest. A possible numbered filename gap creates one blocking pending question; an unreadable or uncertain page creates a per-page blocking question. Order mismatch alone is shown as a flag and does not block, since the files can be reordered. Existing inventory versions and image sources are left intact.
