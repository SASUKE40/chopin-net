# Pieces

Put ABC (`.abc`) and MIDI (`.mid`, `.midi`) files in this folder.

- An `.abc` file and a `.mid` file with the same base name are one piece.
- The site shows ABC as sheet music. The site shows a MIDI-only piece as a piano roll.
- An `.abc` file can hold more than one tune. Start each tune with an `X:` line. Each tune becomes a different piece.
- The `T:` line gives the title. If there is no `T:` line, the file name gives the title.

The build also finds pieces in `examples/`, `skills/*/examples/`, and `skills/*/pieces/`. See [scripts/README.md](../scripts/README.md).
