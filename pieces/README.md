# Pieces

Put ABC (`.abc`) and MIDI (`.mid`, `.midi`) files in this folder.

- An `.abc` file and a `.mid` file with the same base name are one piece.
- The site shows ABC as sheet music. The site shows a MIDI-only piece as a piano roll.
- If a piece has a `.mid` file, the site plays the MIDI with the sustain pedal (CC64). The highlight on the sheet music follows the MIDI timing.
- If a piece has no `.mid` file, the site plays the ABC.
- A `.mid` file pairs with an `.abc` file only if the `.abc` file holds one tune.
- An `.abc` file can hold more than one tune. Start each tune with an `X:` line. Each tune becomes a different piece.
- The `T:` line gives the title. If there is no `T:` line, the file name gives the title.

The build also finds pieces in `examples/`, `skills/*/examples/`, and `skills/*/pieces/`. See [scripts/README.md](../scripts/README.md).
