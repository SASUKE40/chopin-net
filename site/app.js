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
};

const players = new Set();

function pauseOthers(current) {
  for (const p of players) if (p !== current) p.pause();
}

function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function card(piece) {
  const node = el(`
    <article class="piece" id="${piece.id}">
      <h2>${escapeHtml(piece.title)}</h2>
      <div class="controls">
        <button class="play" type="button" aria-label="Play">${ICONS.play}${ICONS.pause}${ICONS.spin}</button>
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

function bindCommon(ui, player) {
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

// The card heading already names the piece, so drop header text fields
// (title, composer, rhythm, origin, notes...) that abcjs would engrave above the staff.
function withoutHeaderText(abc) {
  const lines = abc.split(/\r?\n/);
  const k = lines.findIndex((l) => /^K:/.test(l));
  return lines.filter((l, i) => i > k || !/^[TCRAOSNZHBDGF]:/.test(l)).join("\n");
}

class AbcPiece {
  constructor(piece, ui, abcText) {
    this.ui = ui;
    const layout = scoreLayout(ui.score.clientWidth || window.innerWidth);
    [this.visual] = ABCJS.renderAbc(ui.score, withoutHeaderText(abcText), {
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
    bindCommon(ui, this);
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
    if (first) {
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
    const playing = this.synth.isStarted;
    this.ui.node.classList.toggle("playing", playing);
    this.ui.button.setAttribute("aria-label", playing ? "Pause" : "Play");
  }

  async toggle() {
    if (!this.synth.isStarted) pauseOthers(this);
    const firstLoad = !this.synth.isLoaded;
    if (firstLoad) this.ui.node.classList.add("loading");
    try {
      await this.synth.play();
    } finally {
      this.ui.node.classList.remove("loading");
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

  showTempo() {
    this.ui.tempoOut.value = String(Math.round((this.baseBpm * Number(this.ui.tempo.value)) / 100));
  }

  async setTempo(warp) {
    if (!this.synth.isLoaded) {
      this.synth.warp = warp;
      return;
    }
    this.ui.node.classList.add("loading");
    try {
      await this.synth.setWarp(warp);
      this.ensureCursor();
    } finally {
      this.ui.node.classList.remove("loading");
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

class MidiPiece {
  constructor(piece, ui) {
    this.ui = ui;
    this.baseBpm = 100;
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
    this.player.src = piece.midi;
    bindCommon(ui, this);
  }

  tick() {
    if (!this.player.playing) return;
    setProgress(this.ui, this.fraction());
    requestAnimationFrame(() => this.tick());
  }

  updateState() {
    const playing = !!this.player.playing;
    this.ui.node.classList.toggle("playing", playing);
    this.ui.button.setAttribute("aria-label", playing ? "Pause" : "Play");
  }

  async toggle() {
    if (this.player.playing) return this.pause();
    pauseOthers(this);
    this.ui.node.classList.add("loading");
    await this.ready;
    this.ui.node.classList.remove("loading");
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

  showTempo() {
    this.ui.tempoOut.value = String(Math.round((this.baseBpm * Number(this.ui.tempo.value)) / 100));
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

async function main() {
  const root = document.getElementById("pieces");
  const { pieces } = await fetch("pieces/manifest.json", { cache: "no-cache" }).then((r) => r.json());
  const needsMidi = pieces.some((p) => !p.abc && p.midi);
  const midiReady = needsMidi ? loadMidiBundle() : null;

  for (const piece of pieces) {
    const ui = card(piece);
    root.appendChild(ui.node);
    if (piece.abc) {
      const text = await fetch(piece.abc).then((r) => r.text());
      players.add(new AbcPiece(piece, ui, text));
    } else if (piece.midi) {
      await midiReady;
      players.add(new MidiPiece(piece, ui));
    }
  }
}

main();
