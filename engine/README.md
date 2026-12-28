# Tribune video engine

`python3 render_spec.py spec.json --preview` writes a contact sheet; without `--preview` it renders the MP4 (1080x1920, 30 fps) with music.
Scene types: statement, number, list, bars, point (one analytical point with a bar graph), feature (a simplified app feature view from `features.py` with the coaching decision), endcard (see the docstring). Every video is exactly 6 s total, including the 0.2 s cover. Endcard kinds: `app`, `tribune`, or `none` (no trailing card — daily social from Dec 17, 2026; also `"endcard": false`). `v1_analytics.py`, `v2_whiteboard.py`, `v4_onepoint.py` are reference scripts for custom 3D scenes (court, shot columns, play diagrams) built on `engine.py`.
Requires Python 3 with Pillow and numpy, and ffmpeg. Fonts (Libre Caslon Text, Inter; SIL Open Font License) are in `fonts/`.
Music is NOT stored here: it lives on John's Mac in Documents/Tribune/music.

Default theme: `dark`, the Tribune look (default again from Dec 5, 2026): black field, ivory Caslon serif, champagne accents, tracked small-caps labels, 3D scripts (v1/v2/v4) work. White theme (Dec 4-5, 2026, opt-in with `"theme": "white"`, not used for Tribune social): the Nike-app direction of the Substitution white redesign. White page, bold black Inter Tight in sentence case (no tracked capitals), left-aligned, black hairlines, solid and outlined black bars, a black pill on the end card; the masthead wordmark stays in the Caslon serif. Cover photo frame stays dark. Inter Tight (OFL, `fonts/OFL-InterTight.txt`) is in `fonts/` as static Medium/SemiBold/Bold.
