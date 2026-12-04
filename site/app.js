const ABCJS = window.ABCJS;
const PIANO_SOUNDFONT = "https://paulrosen.github.io/midi-js-soundfonts/FluidR3_GM/";
const MIDI_PLAYER_BUNDLE =
  "https://cdn.jsdelivr.net/combine/npm/tone@14.7.58,npm/@magenta/music@1.23.1/es6/core.js,npm/focus-visible@5,npm/html-midi-player@1.5.0";
const MIDI_SOUNDFONT = "https://storage.googleapis.com/magentadata/js/soundfonts/salamander";

const ICONS = {
  play: '<svg class="i-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>',
  pause: '<svg class="i-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>',
  spin: '<svg class="i-spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M12 3a9 9 0 1 0 9 9"/></svg>',
  metronome: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.5 3h5l4 18h-13z"/><path d="M12 15l6-9"/><path d="M7.5 15h9"/></svg>',
  back: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
};
const PLAY_ICONS = ICONS.play + ICONS.pause + ICONS.spin;

const grid = document.getElementById("grid");
const stage = document.getElementById("stage");
const entries = new Map();
let current = null;
let gridScroll = 0;

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function pauseOthers(except) {
  for (const e of entries.values()) if (e.player && e.player !== except) e.player.pause();
}

// The card heading already names the piece, so drop header text fields
// (title, composer, rhythm, origin, notes...) that abcjs would engrave above the staff.
function withoutHeaderText(abc, { dropTempo = false } = {}) {
  const lines = abc.split(/\r?\n/);
  const k = lines.findIndex((l) => /^K:/.test(l));
  const fields = dropTempo ? /^[TCRAOSNZHBDGFQ]:/ : /^[TCRAOSNZHBDGF]:/;
  return lines.filter((l, i) => i > k || !fields.test(l)).join("\n");
}

/* ---------- grid ---------- */

function gridCard(piece) {
  const node = el(`
    <div class="card" data-id="${piece.id}">
      <a href="#/${encodeURIComponent(piece.id)}">
        <h2>${escapeHtml(piece.title)}</h2>
        <div class="thumb"></div>
      </a>
      <button class="play mini" type="button" aria-label="Play">${PLAY_ICONS}</button>
    </div>`);
  return { node, thumb: node.querySelector(".thumb"), button: node.querySelector(".play") };
}

// Renders the whole tune narrowly, then crops the SVG to its first system.
function abcThumbnail(thumb, abcText) {
  const target = document.createElement("div");
  thumb.replaceChildren(target);
  ABCJS.renderAbc(target, withoutHeaderText(abcText, { dropTempo: true }), {
    add_classes: true,
    staffwidth: 420,
    scale: 1,
    paddingtop: 0,
    paddingbottom: 0,
    paddingleft: 0,
    paddingright: 0,
    wrap: { minSpacing: 1.4, maxSpacing: 2.4, preferredMeasuresPerLine: 3 },
  });
  const svg = target.querySelector("svg");
  if (!svg) return;
  for (const node of svg.querySelectorAll('[class*="abcjs-l"]')) {
    const line = [...node.classList].find((c) => /^abcjs-l\d+$/.test(c));
    if (line && line !== "abcjs-l0") node.remove();
  }
  const parts = svg.querySelectorAll(".abcjs-l0");
  if (!parts.length) return;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of parts) {
    const b = p.getBBox();
    if (!b.width && !b.height) continue;
    x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y);
    x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height);
  }
  const pad = 6;
  svg.setAttribute("viewBox", `${x0 - pad} ${y0 - pad} ${x1 - x0 + pad * 2} ${y1 - y0 + pad * 2}`);
  svg.removeAttribute("width");
  svg.removeAttribute("height");
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  target.removeAttribute("style");
}

async function midiThumbnail(target, url) {
  const ns = await window.core.urlToNoteSequence(url);
  const notes = ns.notes.filter((n) => n.startTime < 8);
  if (!notes.length) return;
  const lo = Math.min(...notes.map((n) => n.pitch));
  const hi = Math.max(...notes.map((n) => n.pitch));
  const end = Math.max(...notes.map((n) => n.endTime));
  const W = 400, H = 160, rows = Math.max(12, hi - lo + 1);
  const rects = notes.map((n) => {
    const x = (n.startTime / end) * W;
    const w = Math.max(3, ((n.endTime - n.startTime) / end) * W - 1);
    const y = H - ((n.pitch - lo + 1) / rows) * H;
    return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${Math.max(3, H / rows - 1).toFixed(1)}" rx="1.5"/>`;
  });
  target.innerHTML = `<div><svg class="roll" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">${rects.join("")}</svg></div>`;
}

/* ---------- detail ---------- */

function detailView(piece) {
  const node = el(`
    <article class="piece" data-id="${piece.id}">
      <header class="piece-head">
        <a class="back" href="#/" aria-label="All pieces">${ICONS.back}</a>
        <h2>${escapeHtml(piece.title)}</h2>
      </header>
      <div class="controls">
        <button class="play" type="button" aria-label="Play">${PLAY_ICONS}</button>
        <div class="progress" role="slider" tabindex="0" aria-label="Position" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
          <div class="track"><div class="fill"></div></div>
        </div>
        <label class="tempo">${ICONS.metronome}
          <input type="range" min="50" max="150" step="5" value="100" aria-label="Tempo">
          <output></output>
        </label>
      </div>
      <div class="score"></div>
    </article>`);
  return {
    node,
    button: node.querySelector(".play"),
    progress: node.querySelector(".progress"),
    fill: node.querySelector(".fill"),
    tempo: node.querySelector(".tempo input"),
    tempoOut: node.querySelector(".tempo output"),
    score: node.querySelector(".score"),
  };
}

function setProgress(ui, fraction) {
  const pct = Math.max(0, Math.min(1, fraction)) * 100;
  ui.fill.style.width = `${pct}%`;
  ui.progress.setAttribute("aria-valuenow", String(Math.round(pct)));
}

function bindControls(ui, player) {
  ui.button.addEventListener("click", () => player.toggle());
  const seekFromPointer = (e) => {
    const r = ui.progress.getBoundingClientRect();
    player.seek((e.clientX - r.left) / r.width);
  };
  ui.progress.addEventListener("pointerdown", (e) => {
    ui.progress.setPointerCapture(e.pointerId);
    seekFromPointer(e);
  });
  ui.progress.addEventListener("pointermove", (e) => {
    if (ui.progress.hasPointerCapture(e.pointerId)) seekFromPointer(e);
  });
  ui.progress.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -0.05, ArrowRight: 0.05 }[e.key];
    if (step) {
      e.preventDefault();
      player.seek(player.fraction() + step);
    }
  });
  ui.tempo.addEventListener("input", () => player.showTempo());
  ui.tempo.addEventListener("change", () => player.setTempo(Number(ui.tempo.value)));
  player.showTempo();
}

function scoreLayout(width) {
  if (width < 520) return { staffwidth: Math.max(280, width - 24), measures: 2 };
  if (width < 760) return { staffwidth: width - 40, measures: 3 };
  return { staffwidth: Math.min(860, width - 56), measures: 4 };
}

class BasePlayer {
  constructor(entry, ui) {
    this.entry = entry;
    this.ui = ui;
    this.baseBpm = 100;
  }

  mark(cls, on) {
    this.ui.node.classList.toggle(cls, on);
    this.entry.card.node.classList.toggle(cls, on);
  }

  setPlayingState(playing) {
    this.mark("playing", playing);
    const label = playing ? "Pause" : "Play";
    this.ui.button.setAttribute("aria-label", label);
    this.entry.card.button.setAttribute("aria-label", label);
  }

  visible() {
    return current === this.entry;
  }

  showTempo() {
    this.ui.tempoOut.value = String(Math.round((this.baseBpm * Number(this.ui.tempo.value)) / 100));
  }
}

class AbcPlayer extends BasePlayer {
  constructor(entry, ui) {
    super(entry, ui);
    const layout = scoreLayout(ui.score.clientWidth || stage.clientWidth || window.innerWidth);
    [this.visual] = ABCJS.renderAbc(ui.score, withoutHeaderText(entry.abcText), {
      add_classes: true,
      responsive: "resize",
      staffwidth: layout.staffwidth,
      wrap: { minSpacing: 1.6, maxSpacing: 2.6, preferredMeasuresPerLine: layout.measures },
      paddingleft: 0,
      paddingright: 0,
    });
    this.baseBpm = Math.round(this.visual.getBpm()) || 100;
    this.synth = new ABCJS.synth.SynthController();
    this.synth.setTune(this.visual, false, { soundFontUrl: PIANO_SOUNDFONT, program: 0 });
    this.svg = ui.score.querySelector("svg");
    this.lit = [];
    this.cursor = null;

    const self = this;
    this.synth.cursorControl = {
      beatSubdivisions: 4,
      onStart() { self.ensureCursor(); },
      onBeat(beat, total) { setProgress(ui, total ? beat / total : 0); },
      onEvent(ev) { self.highlight(ev); },
      onFinished() { self.clearHighlight(); self.updateState(); setProgress(ui, 0); },
    };
    bindControls(ui, this);
  }

  ensureCursor() {
    if (this.cursor || !this.svg) return;
    this.cursor = document.createElementNS("http://www.w3.org/2000/svg", "line");
    this.cursor.setAttribute("class", "abcjs-cursor");
    this.svg.appendChild(this.cursor);
  }

  highlight(ev) {
    if (ev.measureStart && ev.left === null) return;
    for (const n of this.lit) n.classList.remove("abcjs-highlight");
    this.lit = (ev.elements || []).flat();
    for (const n of this.lit) n.classList.add("abcjs-highlight");
    if (this.cursor) {
      this.cursor.setAttribute("x1", ev.left - 2);
      this.cursor.setAttribute("x2", ev.left - 2);
      this.cursor.setAttribute("y1", ev.top);
      this.cursor.setAttribute("y2", ev.top + ev.height);
    }
    const first = this.lit[0];
    if (first && this.visible()) {
      const r = first.getBoundingClientRect();
      const top = this.ui.node.querySelector(".controls").getBoundingClientRect().bottom;
      if (r.top < top || r.bottom > window.innerHeight) {
        window.scrollBy({ top: r.top - top - window.innerHeight * 0.25, behavior: "smooth" });
      }
    }
  }

  clearHighlight() {
    for (const n of this.lit) n.classList.remove("abcjs-highlight");
    this.lit = [];
    if (this.cursor) for (const a of ["x1", "x2", "y1", "y2"]) this.cursor.setAttribute(a, 0);
  }

  updateState() {
    this.setPlayingState(this.synth.isStarted);
  }

  async toggle() {
    if (!this.synth.isStarted) pauseOthers(this);
    if (!this.synth.isLoaded) this.mark("loading", true);
    try {
      await this.synth.play();
    } finally {
      this.mark("loading", false);
      this.updateState();
    }
  }

  pause() {
    if (!this.synth.isStarted) return;
    this.synth.pause();
    this.synth.isStarted = false;
    this.updateState();
  }

  fraction() { return this.synth.percent || 0; }

  seek(fraction) {
    const f = Math.max(0, Math.min(1, fraction));
    setProgress(this.ui, f);
    if (this.synth.isLoaded) this.synth.seek(f);
    else this.synth.percent = f;
  }

  async setTempo(warp) {
    if (!this.synth.isLoaded) {
      this.synth.warp = warp;
      return;
    }
    this.mark("loading", true);
    try {
      await this.synth.setWarp(warp);
      this.ensureCursor();
    } finally {
      this.mark("loading", false);
      this.updateState();
    }
  }
}

let midiBundle;
function loadMidiBundle() {
  midiBundle ??= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = MIDI_PLAYER_BUNDLE;
    s.onload = resolve;
    s.onerror = reject;
    document.head.appendChild(s);
  });
  return midiBundle;
}

class MidiPlayer extends BasePlayer {
  constructor(entry, ui) {
    super(entry, ui);
    this.original = null;
    this.player = document.createElement("midi-player");
    this.player.setAttribute("sound-font", MIDI_SOUNDFONT);
    this.visualizer = document.createElement("midi-visualizer");
    this.visualizer.setAttribute("type", "staff");
    ui.score.append(this.visualizer, this.player);
    this.player.addVisualizer(this.visualizer);
    this.ready = new Promise((resolve) => this.player.addEventListener("load", resolve, { once: true }));
    this.ready.then(() => {
      this.original = this.player.noteSequence;
      const qpm = this.original.tempos?.[0]?.qpm;
      if (qpm) this.baseBpm = Math.round(qpm);
      this.visualizer.noteSequence = this.original;
      this.showTempo();
    });
    this.player.addEventListener("start", () => { this.updateState(); this.tick(); });
    this.player.addEventListener("stop", (e) => {
      this.updateState();
      if (e.detail?.finished) {
        this.player.currentTime = 0;
        setProgress(ui, 0);
      }
    });
    this.player.src = entry.piece.midi;
    bindControls(ui, this);
  }

  tick() {
    if (!this.player.playing) return;
    setProgress(this.ui, this.fraction());
    requestAnimationFrame(() => this.tick());
  }

  updateState() {
    this.setPlayingState(!!this.player.playing);
  }

  async toggle() {
    if (this.player.playing) return this.pause();
    pauseOthers(this);
    this.mark("loading", true);
    await this.ready;
    this.mark("loading", false);
    this.player.start();
  }

  pause() {
    if (this.player.playing) this.player.stop();
  }

  fraction() {
    const d = this.player.duration;
    return d ? this.player.currentTime / d : 0;
  }

  seek(fraction) {
    const f = Math.max(0, Math.min(1, fraction));
    setProgress(this.ui, f);
    if (this.player.duration) this.player.currentTime = f * this.player.duration;
  }

  async setTempo(warp) {
    await this.ready;
    const scale = 100 / warp;
    const pos = this.fraction();
    const wasPlaying = this.player.playing;
    this.pause();
    const ns = window.core.sequences.clone(this.original);
    for (const n of ns.notes) {
      n.startTime *= scale;
      n.endTime *= scale;
    }
    for (const t of ns.tempos || []) {
      t.time *= scale;
      t.qpm /= scale;
    }
    ns.totalTime *= scale;
    this.ready = new Promise((resolve) => this.player.addEventListener("load", resolve, { once: true }));
    this.player.noteSequence = ns;
    await this.ready;
    this.visualizer.noteSequence = ns;
    this.seek(pos);
    if (wasPlaying) this.player.start();
  }
}

// Detail views are built on first use (opening the piece or quick play from its
// card) and kept in the stage, laid out but hidden, so abcjs can measure them.
async function ensurePlayer(entry) {
  if (entry.player) return entry.player;
  entry.building ??= (async () => {
    const ui = detailView(entry.piece);
    stage.appendChild(ui.node);
    if (entry.piece.abc) {
      entry.player = new AbcPlayer(entry, ui);
    } else {
      await loadMidiBundle();
      entry.player = new MidiPlayer(entry, ui);
    }
    entry.ui = ui;
    return entry.player;
  })();
  return entry.building;
}

/* ---------- routing ---------- */

function idFromHash() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  return entries.has(h) ? h : null;
}

async function route() {
  const id = idFromHash();
  const leavingGrid = !document.body.classList.contains("detail") && id;
  if (leavingGrid) gridScroll = window.scrollY;
  if (current?.ui) current.ui.node.classList.remove("current");
  current = id ? entries.get(id) : null;
  document.body.classList.toggle("detail", !!current);
  if (current) {
    await ensurePlayer(current);
    if (current !== entries.get(idFromHash())) return;
    current.ui.node.classList.add("current");
    document.title = `${current.piece.title} · chopin-net`;
    window.scrollTo(0, 0);
  } else {
    document.title = "chopin-net";
    window.scrollTo(0, gridScroll);
  }
}

async function main() {
  const { pieces } = await fetch("pieces/manifest.json", { cache: "no-cache" }).then((r) => r.json());
  const needsMidi = pieces.some((p) => !p.abc && p.midi);
  if (needsMidi) loadMidiBundle();

  for (const piece of pieces) {
    const card = gridCard(piece);
    grid.appendChild(card.node);
    const entry = { piece, card, player: null, ui: null, abcText: null };
    entries.set(piece.id, entry);
    card.button.addEventListener("click", async () => {
      const player = await ensurePlayer(entry);
      player.toggle();
    });
  }

  window.addEventListener("hashchange", route);
  route();

  for (const entry of entries.values()) {
    const { piece, card } = entry;
    if (piece.abc) {
      entry.abcText = await fetch(piece.abc).then((r) => r.text());
      abcThumbnail(card.thumb, entry.abcText);
    } else if (piece.midi) {
      loadMidiBundle().then(() => midiThumbnail(card.thumb, piece.midi)).catch(() => {});
    }
  }
}

main();
