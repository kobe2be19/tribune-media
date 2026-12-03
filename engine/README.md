# Tribune video engine

`python3 render_spec.py spec.json --preview` writes a contact sheet; without `--preview` it renders the MP4 (1080x1920, 30 fps) with music.
Scene types: statement, number, list, bars (see the docstring). `v1_analytics.py`, `v2_whiteboard.py`, `v4_onepoint.py` are reference scripts for custom 3D scenes (court, shot columns, play diagrams) built on `engine.py`.
Requires Python 3 with Pillow and numpy, and ffmpeg. Fonts (Libre Caslon Text, Inter; SIL Open Font License) are in `fonts/`.
Music is NOT stored here: it lives on John's Mac in Documents/Tribune/music.
