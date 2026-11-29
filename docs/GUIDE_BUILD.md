# Rebuilding the optional PDF guide

The original verified two-page PDF is included in the album. Rebuilding it is optional.

Install Python dependencies: `python -m pip install reportlab pypdf`.
Install DejaVu Sans and DejaVu Sans Bold separately. On Windows, set the environment variable `PROCYON_FONT_DIR` to a directory containing DejaVuSans.ttf and DejaVuSans-Bold.ttf. On Linux the default directory is /usr/share/fonts/truetype/dejavu.

Run from the repository root: `python album/Build_Source/build_guide.py --manifest album/Manifest.json --output Rebuilt_Guide.pdf`.

The guide generator has been adapted to remove the original workstation-specific paths. The supplied PDF is unchanged. The optional guide was not re-rendered for this publication.
