# Scripts

## build-site.mjs

This script builds the static site into `_site/`. The Pages workflow (`.github/workflows/pages.yml`) runs it.

The script does these steps:

1. It copies `site/` into `_site/`.
2. It finds all the pieces in `pieces/`, `examples/`, `skills/*/examples/`, and `skills/*/pieces/`. If two files have the same name, the first file found is used.
3. It copies each piece into `_site/pieces/`.
4. It writes `_site/pieces/manifest.json`. The web UI reads this file.

To build and preview the site:

```sh
node scripts/build-site.mjs && python3 -m http.server -d _site 8080
```
