# Tribune video engine

`python3 render_spec.py spec.json --preview` writes a contact sheet; without `--preview` it renders the MP4 (1080x1920, 30 fps) with music.
Scene types: statement, number, list, bars (see the docstring). `v1_analytics.py`, `v2_whiteboard.py`, `v4_onepoint.py` are reference scripts for custom 3D scenes (court, shot columns, play diagrams) built on `engine.py`.
Requires Python 3 with Pillow and numpy, and ffmpeg. Fonts (Libre Caslon Text, Inter; SIL Open Font License) are in `fonts/`.
Music is NOT stored here: it lives on John's Mac in Documents/Tribune/music.

White theme (from Dec 4, 2026, default in `render_spec.py`): the Nike-app direction of the Substitution white redesign. White page, bold black Inter Tight in sentence case (no tracked capitals), left-aligned, black hairlines, solid and outlined black bars, a black pill on the end card; the masthead wordmark stays in the Caslon serif. Cover photo frame stays dark. `"theme": "dark"` renders the original look. Inter Tight (OFL, `fonts/OFL-InterTight.txt`) is in `fonts/` as static Medium/SemiBold/Bold. The custom 3D scripts (v1/v2/v4) are still dark-only.
