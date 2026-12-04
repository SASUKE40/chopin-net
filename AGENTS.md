# AGENTS.md

Obey all the rules in this file. They apply to all agents and all contributors.

## UI guide

This guide is for the web UI in `site/`.

- Avoid unnecessary secondary labels and descriptions. Let the layout do the explaining.
- Avoid unnecessary supporting text, descriptive copy, and redundant UI microcopy.

## Writing guide

Write all prose in ASD-STE100 Simplified Technical English (STE). This includes docs, READMEs, code comments, commit messages, and UI text.

Official source: [ASD-STE100](https://www.asd-ste100.org/). Get the full specification and dictionary from that site.

### Words

- Use approved words from the STE dictionary. Use each word only with its approved meaning and part of speech. For example, "close" is a verb only (not "near").
- Use one word for one meaning. Use one meaning for one word.
- You can use technical names (for example, `manifest.json`, "piano roll", "MIDI") and technical verbs (for example, "commit", "push", "render").
- Use the same technical name for the same item all the time. Do not use synonyms.
- Do not use the -ing form of a verb as a noun or as a modifier, unless it is part of a technical name.
- Use only these verb tenses: simple present, simple past, and simple future.
- Use the past participle only as an adjective or in the passive voice.
- Do not make noun clusters of more than three words.
- Use "the", "a", or "this" before a noun when possible. Do not remove words to make a sentence shorter.

### Sentences

- Procedural sentences must be a maximum of 20 words.
- Descriptive sentences must be a maximum of 25 words.
- Write one instruction in each sentence. Two actions in one sentence are permitted only when they occur at the same time.
- Use the imperative (command) form for instructions.
- Use the active voice. Use the passive voice only in descriptive text, and only when the agent is not known.
- Put a condition before the instruction. Example: "If the build fails, read the log."
- Use a vertical list for a sequence of steps.

### Paragraphs

- Write one topic in each paragraph.
- A paragraph must be a maximum of six sentences.

### Examples

| Before | After |
| --- | --- |
| The build script should be run prior to previewing the site. | Run the build script. Then open the site preview. |
| Clicking on a card will open the selected piece and start playback. | To open a piece, click its card. To start playback, click "Play". |
| Make sure all of the pieces have been placed into the folder. | Make sure that all pieces are in `pieces/`. |
| Fixed a bug where playback was failing on Safari | Fix playback on Safari |

### Commit messages

- Write the subject in the imperative. Keep it to a maximum of 72 characters. Do not put a period at the end.
- If you add a body, write it in STE. Tell why you made the change.

## Project conventions

- Commit as Edward Evans. Sign all commits and tags with the project GPG key.
- Commit on `main` and push directly to `main`. Do not use feature branches or pull requests.
- Do not add Cursor attribution. Do not add "Co-authored-by" trailers or tool names to commits.
- Other agents push to `main` too. Run `git pull --rebase` before you push.
- Do not force-push.
- Do not commit secrets or local machine paths.
