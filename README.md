# chopin-net

A website that shows and plays generated piano pieces in the style of Chopin.

Live site: <https://edward40.com/chopin-net/>

## Layout

- `pieces/`: the pieces, as ABC and MIDI files. See [pieces/README.md](pieces/README.md).
- `site/`: the static web UI.
- `scripts/`: the site build script. See [scripts/README.md](scripts/README.md).
- `scripts/perform/`: makes an expressive MIDI performance from an ABC file. See [scripts/perform/README.md](scripts/perform/README.md).
- `skills/chopin-composer/`: an agent skill that writes Chopin-style pieces. See [SKILL.md](skills/chopin-composer/SKILL.md). Its data scripts are in `scripts/`.
- `.github/workflows/pages.yml`: builds and publishes the site to GitHub Pages.
- `AGENTS.md`: the rules for agents and contributors.

## Add a piece

1. Put an `.abc` file, a `.mid` file, or both in `pieces/`.
2. Push to `main`. The Pages workflow publishes the site.

## Preview the site

```sh
node scripts/build-site.mjs && python3 -m http.server -d _site 8080
```

Then open <http://localhost:8080>.
