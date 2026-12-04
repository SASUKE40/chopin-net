#!/usr/bin/env node
// Builds the static GitHub Pages site into _site/: copies site/ and every
// discovered piece, and writes pieces/manifest.json for the front end.
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, extname, join, relative } from "node:path";

const root = new URL("..", import.meta.url).pathname;
const out = join(root, "_site");

// Searched in order; the first file seen for a given slug wins.
const SOURCES = ["pieces", "examples", "skills/*/examples", "skills/*/pieces"];
const EXTS = new Set([".abc", ".mid", ".midi"]);

function expand(pattern) {
  const parts = pattern.split("/");
  let dirs = [root];
  for (const part of parts) {
    const next = [];
    for (const dir of dirs) {
      if (part === "*") {
        if (!existsSync(dir)) continue;
        for (const name of readdirSync(dir)) {
          if (statSync(join(dir, name)).isDirectory()) next.push(join(dir, name));
        }
      } else {
        next.push(join(dir, part));
      }
    }
    dirs = next;
  }
  return dirs.filter((d) => existsSync(d) && statSync(d).isDirectory());
}

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

// The CDN in front of Pages keeps JS, CSS and piece files for hours. Add a
// content hash to each URL so that a new index.html never loads old files.
function versioned(url) {
  const hash = createHash("sha256").update(readFileSync(join(out, url))).digest("hex").slice(0, 10);
  return `${url}?v=${hash}`;
}

function slugify(s) {
  return s.toLowerCase().replace(/\.[^.]+$/, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

function titleFromFile(file) {
  return basename(file, extname(file)).replace(/[-_]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function header(tune, field) {
  const m = tune.match(new RegExp(`^${field}:\\s*(.+)$`, "m"));
  return m ? m[1].trim() : undefined;
}

// A .abc file may hold several tunes, each starting at an X: line.
function splitTunes(text) {
  const starts = [...text.matchAll(/^X:/gm)].map((m) => m.index);
  if (starts.length === 0) return [text];
  return starts.map((s, i) => text.slice(s, starts[i + 1] ?? text.length).trim() + "\n");
}

rmSync(out, { recursive: true, force: true });
cpSync(join(root, "site"), out, { recursive: true });
mkdirSync(join(out, "pieces"), { recursive: true });

const files = SOURCES.flatMap(expand)
  .flatMap(walk)
  .filter((f) => EXTS.has(extname(f).toLowerCase()))
  .sort();

const bySlug = new Map();
for (const file of files) {
  const slug = slugify(basename(file));
  const entry = bySlug.get(slug) ?? { slug, sources: [] };
  entry.sources.push(file);
  bySlug.set(slug, entry);
}

const pieces = [];
for (const { slug, sources } of bySlug.values()) {
  const abc = sources.find((f) => extname(f).toLowerCase() === ".abc");
  const mid = sources.find((f) => extname(f).toLowerCase() !== ".abc");
  let midUrl;
  if (mid) {
    midUrl = `pieces/${slug}.mid`;
    cpSync(mid, join(out, midUrl));
    midUrl = versioned(midUrl);
  }
  if (abc) {
    const tunes = splitTunes(readFileSync(abc, "utf8"));
    tunes.forEach((tune, i) => {
      const id = tunes.length > 1 ? `${slug}-${i + 1}` : slug;
      const abcUrl = `pieces/${id}.abc`;
      writeFileSync(join(out, abcUrl), tune);
      pieces.push({
        id,
        title: header(tune, "T") ?? titleFromFile(abc),
        genre: header(tune, "R"),
        key: header(tune, "K"),
        abc: versioned(abcUrl),
        midi: tunes.length === 1 ? midUrl : undefined,
        source: relative(root, abc),
      });
    });
  } else {
    pieces.push({ id: slug, title: titleFromFile(mid), midi: midUrl, source: relative(root, mid) });
  }
}

pieces.sort((a, b) => a.title.localeCompare(b.title));
writeFileSync(join(out, "pieces", "manifest.json"), JSON.stringify({ pieces }, null, 2) + "\n");
writeFileSync(join(out, ".nojekyll"), "");

const indexFile = join(out, "index.html");
let index = readFileSync(indexFile, "utf8");
for (const asset of ["styles.css", "app.js"]) {
  const pattern = new RegExp(`(href|src)="${asset.replace(".", "\\.")}"`);
  if (!pattern.test(index)) throw new Error(`index.html has no reference to ${asset}`);
  index = index.replace(pattern, `$1="${versioned(asset)}"`);
}
writeFileSync(indexFile, index);
console.log(`Built _site with ${pieces.length} piece(s):`);
for (const p of pieces) console.log(`  ${p.id}  ←  ${p.source}`);
