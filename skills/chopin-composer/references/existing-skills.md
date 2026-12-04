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

## What is new in this skill

- The rules come from measured data on a Chopin corpus (190 works), not from general music theory.
- The harmonic rates are checked against expert DCML labels.
- A validator checks the bar durations, the hand ranges and the chord spans before it renders the MIDI.
- A ballade procedure gives a section plan for a large form.
