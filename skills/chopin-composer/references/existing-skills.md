# Existing skills and tools

This list shows public music-composition skills, prompts and tools (survey of December 2026).
The last column tells which part this skill uses.

| Project | License | What it is | Use in this skill |
| --- | --- | --- | --- |
| [jtydhr88/music-composition-skills](https://github.com/jtydhr88/music-composition-skills) | MIT | 29 agent skills for form, counterpoint, development and orchestration. Each piece starts from a written specification sheet. | The plan step: write the form, key and harmony plan before the notes. |
| [rockerBOO/abc-skill](https://github.com/rockerBOO/abc-skill) | see repository | An ABC skill with an analyze, plan, render loop and Python scripts that use only the standard library. | The loop: write ABC, validate, correct, render. |
| [ElectricAlexis/NotaGen](https://github.com/ElectricAlexis/NotaGen) | MIT | A symbolic music model that writes interleaved ABC for each voice, with prompts by period, composer and instrument (Chopin is a composer prompt). | The conversion tools `abc2xml.py` and `xml2abc.py` (by W. G. Vree, LGPL), fetched by `scripts/fetch_tools.sh`. |
| [lllindsey0615/ComposerX](https://github.com/lllindsey0615/ComposerX) | see repository | A multi-agent GPT system that writes ABC, with abc2midi and MuseScore for output. | The roles of the procedure: plan the melody, then the harmony, then the instruments, then check. |
| [linxule/mcp-music-studio](https://github.com/linxule/mcp-music-studio) | AGPL | An MCP server for ABC composition with a score view. | Not used (license). A possible front end. |
| [tubone24/midi-agent-skill](https://github.com/tubone24/midi-agent-skill) | see repository | A skill that writes MIDI with midiutil, with music-theory references. | Not used. This skill writes ABC first, because ABC is easier to read and to correct. |
| [ghchen99/mcp-musescore](https://github.com/ghchen99/mcp-musescore) | MIT | An MCP server that controls MuseScore. | Optional engraving of the MusicXML output. |
| [tskovlund/mcp-score](https://github.com/tskovlund/mcp-score) | MIT | An MCP server for score generation. | Not used. |
| [starryark/ABC-Notation-Skill](https://github.com/starryark/ABC-Notation-Skill) | see repository | A skill for ABC notation syntax. | ABC syntax reference. |
| [ZongziForu/lilypond-score-editor](https://github.com/ZongziForu/lilypond-score-editor) | see repository | A skill that edits LilyPond scores. | Not used. |
| [bitwize-music-studio/claude-ai-music-skills](https://github.com/bitwize-music-studio/claude-ai-music-skills) | CC0 | A song workflow for an audio generator (Suno). | Not used (audio, not notation). |
| [EtienneLescot/claude-music-skill](https://github.com/EtienneLescot/claude-music-skill) | see repository | A skill for live-coded music in Strudel. | Not used. |
| [PhotonCombiner/CoComposer](https://github.com/PhotonCombiner/CoComposer) ([paper](https://arxiv.org/abs/2509.00132)) | none | Five agents: leader, melody, accompaniment, revision, review. The revision agent corrects format and rhythm errors and does not change the music. | The idea only: write the RH, then the LH, then correct the validator errors without a rewrite. |
| [soliblue/songGPT](https://github.com/soliblue/songGPT) | MIT | Runs Claude Code or Codex with a JSON schema for the answer, the ABC and a score. Then it runs abc2midi. | The idea that converter warnings go back to the model as errors. |
| [AlomoesDataScience abc-notation skill](https://github.com/AlomoesDataScience/claude-skills/blob/HEAD/.claude/skills/abc-notation/SKILL.md) | none | A Claude skill for ABC with a header cheat sheet and a bar-length checker. | The idea only. `check_abc.py` is a new implementation. |
| [modelcontextprotocol/ext-apps sheet-music-server](https://github.com/modelcontextprotocol/ext-apps/tree/main/examples/sheet-music-server) | see repository | A minimal MCP example that shows ABC with abcjs. | A possible preview tool. |
| [voho/midi-composer-mcp](https://github.com/voho/midi-composer-mcp) | see repository | Deterministic tools for voice leading, counterpoint and reharmonization. | The rule: the tools hold the rules, the model makes the music. |
| [hf-lin/ChatMusician](https://github.com/hf-lin/ChatMusician) | see repository | A music language model with ABC prompts and MusicTheoryBench (372 questions). | A possible test set for music theory. |
| [kennethreitz/pytheory-skill](https://github.com/kennethreitz/pytheory-skill) | MIT | Skills for the PyTheory library: keys, Roman numerals, secondary dominants. | A model for the SKILL.md layout. A possible harmony checker. |
| [giodl73-repo/SCORE](https://github.com/giodl73-repo/SCORE) | see repository | A brief, a composition specification, then a panel review with a rubric. | The plan headings: form, harmonic language, texture. |

## What is new in this skill

- The rules come from measured data on a Chopin corpus (190 works), not from general music theory.
- The harmonic rates are checked against expert DCML labels.
- A validator checks the bar durations, the hand ranges and the chord spans before it renders the MIDI.
- A ballade procedure gives a section plan for a large form.
