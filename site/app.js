// Log errors to the console only. The page shows no error text.
window.addEventListener("error", (e) => console.error("chopin-net:", e.error ?? e.message));
window.addEventListener("unhandledrejection", (e) => console.error("chopin-net:", e.reason));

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

// The card heading shows the title. Remove the header text fields that abcjs
// puts above the staff (title, composer, rhythm, notes and other fields).
function withoutHeaderText(abc, { dropTempo = false } = {}) {
  const lines = abc.split(/\r?\n/);
  const k = lines.findIndex((l) => /^K:/.test(l));
  const fields = dropTempo ? /^[TCRAOSNZHBDGFQ]:/ : /^[TCRAOSNZHBDGF]:/;
  return lines
    .filter((l, i) => i > k || !fields.test(l))
    .map((l) => (/^V:|\[V:/.test(l) ? l.replace(/\s+(?:name|nm|subname|snm)\s*=\s*("[^"]*"|[^\s\]]+)/g, "") : l))
    .join("\n");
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

// Render the full tune in a narrow width. Then crop the SVG to the first system.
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

// The zoom is the CSS width of one abcjs unit. Phones use a smaller zoom, so
// that two measures fit on one line and the notes stay large enough to read.
function scoreLayout(width) {
  if (width < 520) return { zoom: 0.78, measures: 2 };
  if (width < 760) return { zoom: 0.9, measures: 3 };
  return { zoom: 1, measures: 4 };
}

function contentWidth(el) {
  const cs = getComputedStyle(el);
  return Math.floor(el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight));
}

const debounce = (fn, ms) => {
  let t;
  return () => { clearTimeout(t); t = setTimeout(fn, ms); };
};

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

  // If the score width changed (resize or rotation), render the score again.
  // During playback, wait until playback stops.
  relayout() {
    if (!this.score?.needsRender()) return;
    if (this.isPlaying()) {
      this.pendingLayout = true;
      return;
    }
    this.pendingLayout = false;
    this.applyLayout();
  }

  afterStop() {
    if (this.pendingLayout) setTimeout(() => this.relayout());
  }

  // Tempo changes can come quickly (keyboard steps or taps). Apply them one at
  // a time, and apply only the newest value. Two changes at the same time
  // replace the MIDI sampler during a restart.
  setTempo(warp) {
    this.wantedWarp = warp;
    this.tempoQueue = (this.tempoQueue || Promise.resolve())
      .then(() => (this.wantedWarp === warp ? this.applyTempo(warp) : undefined))
      .catch((error) => console.error(error));
    return this.tempoQueue;
  }

  showTempo() {
    this.ui.tempoOut.value = String(Math.round((this.baseBpm * Number(this.ui.tempo.value)) / 100));
  }
}

class AbcScore {
  constructor(ui, abcText, isVisible) {
    this.ui = ui;
    this.abc = withoutHeaderText(abcText);
    this.isVisible = isVisible;
    this.render();
  }

  // Each line of music is a separate small SVG. On phones, one very tall SVG
  // for a long piece can show as blank.
  render() {
    const width = contentWidth(this.ui.score) || contentWidth(stage) || window.innerWidth;
    const { zoom, measures } = scoreLayout(width);
    this.width = width;
    this.lit = [];
    this.cursor = null;
    [this.visual] = ABCJS.renderAbc(this.ui.score, this.abc, {
      add_classes: true,
      oneSvgPerLine: true,
      staffwidth: Math.round(width / zoom),
      wrap: { minSpacing: 1.6, maxSpacing: 2.6, preferredMeasuresPerLine: measures },
      paddingleft: 0,
      paddingright: 0,
    });
    for (const svg of this.ui.score.querySelectorAll("svg")) {
      const vb = svg.viewBox.baseVal;
      svg.removeAttribute("width");
      svg.removeAttribute("height");
      if (vb?.width) svg.style.aspectRatio = `${vb.width} / ${vb.height}`;
      svg.parentElement.style.height = "";
    }
  }

  needsRender() {
    const width = contentWidth(this.ui.score);
    return width > 0 && Math.abs(width - this.width) > 4;
  }

  bpm() {
    return Math.round(this.visual.getBpm()) || 100;
  }

  // abcjs adds midiPitches to the timing events only after setUpAudio().
  noteEvents() {
    this.visual.setUpAudio();
    return new ABCJS.TimingCallbacks(this.visual, {}).noteTimings.filter(
      (e) => e.type === "event" && e.elements?.length && e.midiPitches?.length,
    );
  }

  highlight(ev) {
    if (ev.measureStart && ev.left === null) return;
    for (const n of this.lit) n.classList.remove("abcjs-highlight");
    this.lit = (ev.elements || []).flat();
    for (const n of this.lit) n.classList.add("abcjs-highlight");
    const svg = this.lit[0]?.closest("svg");
    if (svg) {
      if (!this.cursor) {
        this.cursor = document.createElementNS("http://www.w3.org/2000/svg", "line");
        this.cursor.setAttribute("class", "abcjs-cursor");
      }
      if (this.cursor.parentNode !== svg) svg.appendChild(this.cursor);
      this.cursor.setAttribute("x1", ev.left - 2);
      this.cursor.setAttribute("x2", ev.left - 2);
      this.cursor.setAttribute("y1", ev.top);
      this.cursor.setAttribute("y2", ev.top + ev.height);
    }
    const first = this.lit[0];
    if (first && this.isVisible()) {
      const r = first.getBoundingClientRect();
      const top = this.ui.node.querySelector(".controls").getBoundingClientRect().bottom;
      if (r.top < top || r.bottom > window.innerHeight) {
        window.scrollBy({ top: r.top - top - window.innerHeight * 0.25, behavior: "smooth" });
      }
    }
  }

  clear() {
    for (const n of this.lit) n.classList.remove("abcjs-highlight");
    this.lit = [];
    if (this.cursor) for (const a of ["x1", "x2", "y1", "y2"]) this.cursor.setAttribute(a, 0);
  }
}

class AbcPlayer extends BasePlayer {
  constructor(entry, ui) {
    super(entry, ui);
    this.score = new AbcScore(ui, entry.abcText, () => this.visible());
    this.baseBpm = this.score.bpm();
    this.makeSynth(100, 0);
    bindControls(ui, this);
  }

  makeSynth(warp, percent) {
    const ui = this.ui;
    const self = this;
    this.synth = new ABCJS.synth.SynthController();
    this.synth.warp = warp;
    this.synth.setTune(this.score.visual, false, { soundFontUrl: PIANO_SOUNDFONT, program: 0 });
    this.synth.percent = percent;
    this.synth.cursorControl = {
      beatSubdivisions: 4,
      onBeat(beat, total) { setProgress(ui, total ? beat / total : 0); },
      onEvent(ev) { self.score.highlight(ev); },
      onFinished() { self.score.clear(); self.updateState(); setProgress(ui, 0); },
    };
  }

  isPlaying() {
    return this.synth.isStarted;
  }

  applyLayout() {
    this.score.render();
    this.makeSynth(this.synth.warp, this.synth.percent || 0);
  }

  updateState() {
    this.setPlayingState(this.synth.isStarted);
    if (!this.synth.isStarted) this.afterStop();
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

  async applyTempo(warp) {
    if (!this.synth.isLoaded) {
      this.synth.warp = warp;
      return;
    }
    this.mark("loading", true);
    try {
      await this.synth.setWarp(warp);
    } finally {
      this.mark("loading", false);
      this.updateState();
    }
  }
}

// Tone.js makes its audio context when the bundle loads, with the "interactive"
// latency hint. On phones the small output buffer can underrun in dense
// passages, which gives crackle. Request the "playback" hint for that context.
function withPlaybackLatency(load) {
  const Native = window.AudioContext;
  if (!Native) return load();
  window.AudioContext = class extends Native {
    constructor(options = {}) {
      super({ ...options, latencyHint: "playback" });
    }
  };
  return load().finally(() => (window.AudioContext = Native));
}

// Magenta sends all voices to the Tone.js output at full level. A loud chord
// goes above full scale and clips. Lower the output and limit the peaks.
const MIDI_OUTPUT_DB = -4;
const MIDI_LIMIT_DB = -1;
function configureMidiOutput() {
  const out = window.Tone.getDestination();
  out.volume.value = MIDI_OUTPUT_DB;
  out.chain(new window.Tone.Limiter(MIDI_LIMIT_DB));
}

let midiBundle;
function loadMidiBundle() {
  midiBundle ??= withPlaybackLatency(
    () =>
      new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = MIDI_PLAYER_BUNDLE;
        s.onload = resolve;
        s.onerror = reject;
        document.head.appendChild(s);
      }),
  ).then(configureMidiOutput);
  return midiBundle;
}

// Align the score events to the MIDI notes globally, with dynamic
// programming. Each event takes a short run of MIDI notes, in any order, so
// the spread of a chord and the lead of the melody do not change the match. A
// local error cannot pull the rest of the piece off its position. Trills,
// turns and grace notes add MIDI notes, so a skipped MIDI note costs less
// than a missing score pitch. Long pieces use a band around the diagonal, so
// that the memory stays small. The result gives the time of the first
// matched note for each event, or null.
const ALIGN_MATCH = 2;
const ALIGN_MISS = -1;
const ALIGN_EXTRA = -0.5;
const ALIGN_SLACK = 3;
const ALIGN_SKIP_EVENT = 255;
function alignEvents(sets, notes) {
  const n = sets.length, m = notes.length;
  const w = Math.min(m, Math.max(Math.abs(m - n) + 256, Math.floor(4e6 / Math.max(n, 1))));
  const width = Math.min(2 * w + 1, m + 1);
  const lo = (i) => Math.max(0, Math.min(m + 1 - width, Math.round((i * m) / Math.max(n, 1)) - w));
  const score = new Float32Array((n + 1) * width).fill(-Infinity);
  const back = new Uint8Array((n + 1) * width);
  for (let k = 0; k < width; k++) score[k] = k * ALIGN_EXTRA;
  for (let i = 1; i <= n; i++) {
    const pitches = sets[i - 1];
    const l = lo(i), pl = lo(i - 1), row = i * width, prow = (i - 1) * width;
    const up = (k) => (k >= pl && k < pl + width ? score[prow + k - pl] : -Infinity);
    const maxRun = Math.min(254, pitches.length + ALIGN_SLACK);
    for (let k = l; k < l + width; k++) {
      let best = up(k) + ALIGN_MISS * pitches.length, step = ALIGN_SKIP_EVENT;
      if (k > l && score[row + k - 1 - l] + ALIGN_EXTRA > best) {
        best = score[row + k - 1 - l] + ALIGN_EXTRA;
        step = 0;
      }
      const used = [];
      let gain = 0;
      for (let r = 1; r <= Math.min(maxRun, k); r++) {
        const p = notes[k - r].pitch;
        if (pitches.includes(p) && !used.includes(p)) {
          used.push(p);
          gain += ALIGN_MATCH;
        } else gain += ALIGN_EXTRA;
        const total = up(k - r) + gain + ALIGN_MISS * (pitches.length - used.length);
        if (used.length && total > best) {
          best = total;
          step = r;
        }
      }
      score[row + k - l] = best;
      back[row + k - l] = step;
    }
  }
  const times = new Array(n).fill(null);
  for (let i = n, k = m; i > 0 || k > 0; ) {
    const step = i > 0 ? back[i * width + k - lo(i)] : 0;
    if (step === 0) k--;
    else if (step === ALIGN_SKIP_EVENT) i--;
    else {
      i--;
      for (let j = k - step; j < k; j++) {
        if (sets[i].includes(notes[j].pitch)) times[i] = Math.min(times[i] ?? Infinity, notes[j].startTime);
      }
      k -= step;
    }
  }
  return times;
}

// Find the MIDI onset time (in seconds) for each score event. Then the highlight
// follows the rubato of the performance. If an event has no match, interpolate
// its time from the matched events before and after it.
function alignScoreToMidi(events, notes) {
  const midi = [...notes].sort((a, b) => a.startTime - b.startTime || a.pitch - b.pitch);
  const times = alignEvents(events.map((ev) => [...new Set(ev.midiPitches.map((p) => p.pitch))]), midi);
  const anchors = times.flatMap((t, i) => (t === null ? [] : [i]));
  const totalMs = events.length ? events[events.length - 1].milliseconds || 1 : 1;
  const totalS = midi.length ? midi[midi.length - 1].startTime : 0;
  const msOf = (j) => events[j].milliseconds;
  let a = -1, last = 0;
  return events.map((ev, i) => {
    while (a + 1 < anchors.length && anchors[a + 1] <= i) a++;
    const prev = anchors[a], next = anchors[a + 1];
    let time;
    if (!anchors.length) time = (ev.milliseconds / totalMs) * totalS;
    else if (prev === i) time = times[i];
    else if (prev === undefined) time = Math.max(0, times[next] - (msOf(next) - ev.milliseconds) / 1000);
    else if (next === undefined) time = times[prev] + (ev.milliseconds - msOf(prev)) / 1000;
    else {
      const f = (ev.milliseconds - msOf(prev)) / (msOf(next) - msOf(prev) || 1);
      time = times[prev] + f * (times[next] - times[prev]);
    }
    last = Math.max(last, time);
    return { ev, time: last };
  });
}

// Magenta sends the note event when the audio context starts the note. The
// sound comes out later, by the output latency (large on phones and Bluetooth
// devices). Tone.js wraps the context and does not show outputLatency, so read
// it from the native context.
function outputLatencyMs() {
  const raw = window.Tone?.getContext().rawContext;
  const native = raw?._nativeContext ?? raw;
  return 1000 * ((native?.baseLatency || 0) + (native?.outputLatency || 0));
}

// If a sample buffer is not loaded, Magenta drops the note with an error. Use
// the loaded velocity layer that is nearest for the same pitch instead.
function useNearestLoadedSample(instrument) {
  const proto = Object.getPrototypeOf(instrument);
  if (proto.nearestLoadedFallback) return;
  const getBuffer = proto.getBuffer;
  proto.getBuffer = function (pitch, velocity) {
    try {
      return getBuffer.call(this, pitch, velocity);
    } catch (error) {
      const layers = [...(this.velocities || [])].sort((a, b) => Math.abs(a - velocity) - Math.abs(b - velocity));
      for (const v of layers) {
        const name = `p${pitch}_v${v}`;
        if (this.buffers.has(name) && this.buffers.get(name).loaded) return this.buffers.get(name);
      }
      return undefined;
    }
  };
  proto.nearestLoadedFallback = true;
}

// Play the .mid file of the piece with the Salamander piano and the sustain
// pedal (CC64). If the piece has an ABC score, show the score and highlight it
// in MIDI time. If not, show a staff that is made from the MIDI.
class MidiPlayer extends BasePlayer {
  constructor(entry, ui) {
    super(entry, ui);
    this.original = null;
    this.warp = 100;
    this.timeline = [];
    this.litIndex = -1;
    this.followGeneration = 0;
    this.player = document.createElement("midi-player");
    this.player.setAttribute("sound-font", MIDI_SOUNDFONT);
    if (entry.abcText) {
      this.score = new AbcScore(ui, entry.abcText, () => this.visible());
      this.baseBpm = this.score.bpm();
      ui.score.append(this.player);
    } else {
      this.visualizer = document.createElement("midi-visualizer");
      this.visualizer.setAttribute("type", "staff");
      ui.score.append(this.visualizer, this.player);
      this.player.addVisualizer(this.visualizer);
    }
    this.player.addEventListener("start", () => { this.updateState(); this.tick(); });
    this.player.addEventListener("stop", (e) => {
      this.updateState();
      this.followGeneration++;
      this.litIndex = -1;
      if (e.detail?.finished) {
        this.player.currentTime = 0;
        setProgress(ui, 0);
        this.score?.clear();
      }
    });
    this.player.addEventListener("note", (e) => this.follow(e.detail.note));
    this.ready = this.init(entry.piece.midi);
    bindControls(ui, this);
  }

  // Each new note sequence gets a new Magenta sampler. Its "load" event can come
  // before all sample buffers are decoded, so wait until each buffer is loaded.
  async samplesReady(timeoutMs = 20000) {
    const instruments = [...(this.player.player?.soundFont?.instruments?.values() ?? [])];
    instruments.forEach(useNearestLoadedSample);
    const pending = () =>
      instruments.some((inst) => [...(inst.buffers?._buffers?.values() ?? [])].some((b) => !b.loaded));
    const end = performance.now() + timeoutMs;
    while (pending() && performance.now() < end) await new Promise((r) => setTimeout(r, 50));
  }

  nextLoad() {
    return new Promise((resolve) => this.player.addEventListener("load", resolve, { once: true }));
  }

  async init(url) {
    const loaded = this.nextLoad();
    this.player.src = url;
    await loaded;
    const sustained = window.core.sequences.applySustainControlChanges(this.player.noteSequence);
    this.original = sustained;
    const reloaded = this.nextLoad();
    this.player.noteSequence = sustained;
    await reloaded;
    await this.samplesReady();
    if (this.score) {
      this.timeline = alignScoreToMidi(this.score.noteEvents(), sustained.notes);
    } else {
      const qpm = sustained.tempos?.[0]?.qpm;
      if (qpm) this.baseBpm = Math.round(qpm);
      this.visualizer.noteSequence = sustained;
    }
    this.showTempo();
  }

  // Find the last score event that starts at or before the time t (in seconds
  // of the original MIDI file).
  eventAt(t) {
    let lo = 0, hi = this.timeline.length - 1, idx = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (this.timeline[mid].time <= t) { idx = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return idx;
  }

  follow(note) {
    if (!this.score || !this.timeline.length) return;
    const idx = this.eventAt((note.startTime * this.warp) / 100 + 0.02);
    if (idx < 0 || idx === this.litIndex) return;
    this.litIndex = idx;
    const ev = this.timeline[idx].ev;
    const delay = outputLatencyMs();
    if (delay < 10) return this.score.highlight(ev);
    const generation = this.followGeneration;
    setTimeout(() => {
      if (generation === this.followGeneration && this.player.playing) this.score.highlight(ev);
    }, delay);
  }

  tick() {
    if (!this.player.playing) return;
    setProgress(this.ui, this.fraction());
    requestAnimationFrame(() => this.tick());
  }

  isPlaying() {
    return !!this.player.playing;
  }

  applyLayout() {
    this.score.render();
    this.litIndex = -1;
    if (this.original) this.timeline = alignScoreToMidi(this.score.noteEvents(), this.original.notes);
  }

  updateState() {
    this.setPlayingState(!!this.player.playing);
    if (!this.player.playing) this.afterStop();
  }

  async toggle() {
    if (this.player.playing) return this.pause();
    pauseOthers(this);
    this.mark("loading", true);
    try {
      await this.ready;
      await this.samplesReady();
    } finally {
      this.mark("loading", false);
    }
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
    this.followGeneration++;
    this.litIndex = -1;
    if (!this.score || !this.timeline.length || !this.player.duration) return;
    const idx = this.eventAt((f * this.player.duration * this.warp) / 100);
    if (idx < 0) return this.score.clear();
    this.litIndex = idx;
    this.score.highlight(this.timeline[idx].ev);
  }

  async applyTempo(warp) {
    await this.ready;
    if (warp === this.warp) return;
    const scale = 100 / warp;
    const pos = this.fraction();
    const wasPlaying = this.player.playing;
    this.pause();
    const ns = window.core.sequences.clone(this.original);
    for (const n of ns.notes) {
      n.startTime *= scale;
      n.endTime *= scale;
    }
    for (const cc of ns.controlChanges || []) cc.time *= scale;
    for (const t of ns.tempos || []) {
      t.time *= scale;
      t.qpm /= scale;
    }
    ns.totalTime *= scale;
    this.warp = warp;
    this.ready = this.nextLoad().then(() => this.samplesReady());
    this.player.noteSequence = ns;
    await this.ready;
    if (this.visualizer) this.visualizer.noteSequence = ns;
    this.seek(pos);
    if (wasPlaying) {
      // After the old player stops, Tone.Transport stays "started" for a short time.
      await new Promise((r) => setTimeout(r, 250));
      await this.samplesReady();
      this.player.start();
    }
  }
}

function loadAbcText(entry) {
  entry.abcLoading ??= entry.piece.abc
    ? fetch(entry.piece.abc).then((r) => r.text()).then((t) => (entry.abcText = t))
    : Promise.resolve(null);
  return entry.abcLoading;
}

// Make a detail view only when it is necessary: when you open the piece or
// click Play on its card. The stage is hidden but keeps its layout, so abcjs
// can measure the SVG.
async function ensurePlayer(entry) {
  if (entry.player) return entry.player;
  entry.building ??= (async () => {
    await loadAbcText(entry);
    if (entry.piece.midi) await loadMidiBundle();
    const ui = detailView(entry.piece);
    stage.appendChild(ui.node);
    entry.player = entry.piece.midi ? new MidiPlayer(entry, ui) : new AbcPlayer(entry, ui);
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
  if (pieces.some((p) => p.midi)) loadMidiBundle().catch((error) => console.error("chopin-net: MIDI player", error));

  for (const piece of pieces) {
    const card = gridCard(piece);
    grid.appendChild(card.node);
    const entry = { piece, card, player: null, ui: null, abcText: null, abcLoading: null };
    entries.set(piece.id, entry);
    card.button.addEventListener("click", async () => {
      const player = await ensurePlayer(entry);
      player.toggle();
    });
  }

  // iOS Safari starts Web Audio only from a user gesture. The MIDI player
  // starts later (after an await), so resume the Tone.js context on each tap
  // until it runs. Tone.start() does nothing if WebKit reports "interrupted".
  const unlockAudio = () => {
    const raw = window.Tone?.getContext().rawContext;
    if (raw && raw.state !== "running") raw.resume().catch(() => {});
  };
  document.addEventListener("touchend", unlockAudio, { capture: true, passive: true });
  document.addEventListener("click", unlockAudio, { capture: true });

  window.addEventListener("hashchange", route);
  window.addEventListener(
    "resize",
    debounce(() => {
      for (const e of entries.values()) e.player?.relayout();
    }, 200),
  );
  route();

  // A thumbnail that fails must not stop the other thumbnails or the cards.
  for (const entry of entries.values()) {
    const { piece, card } = entry;
    try {
      if (piece.abc) {
        abcThumbnail(card.thumb, await loadAbcText(entry));
      } else if (piece.midi) {
        await loadMidiBundle();
        await midiThumbnail(card.thumb, piece.midi);
      }
    } catch (error) {
      console.error("chopin-net: thumbnail", piece.id, error);
    }
  }
}

main();
