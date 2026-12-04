# chopin-net

Site: <http://edward40.com/chopin-net/>

## Pieces

Drop `.abc` and/or `.mid` files into `pieces/` (also picked up: `examples/`, `skills/*/examples/`, `skills/*/pieces/`). An `.abc` and `.mid` with the same base name are one piece; ABC is shown as sheet music, MIDI-only pieces get a piano-roll staff.

The Pages workflow (`.github/workflows/pages.yml`) runs `node scripts/build-site.mjs`, which copies `site/` and every piece into `_site/` and writes `pieces/manifest.json`. To preview locally:

```sh
node scripts/build-site.mjs && python3 -m http.server -d _site 8080
```
