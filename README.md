# BoardGameBoxes

Compact, laser-cut **~3 mm plywood** board game storage boxes and organizers engineered for the **Epilog Mini 24 + VisiCut** workflow.

This repository separates **reusable laser-cutting & 3D CAD tooling** (`lib/`, `docs/`) from **game-specific box designs** (`games/`), so new games can be added cleanly using the same verified joinery primitives, SVG validator, and 3D preview pipeline.

---

## Repository Structure

```text
BoardGameBoxes/
├── lib/                               # Reusable Python tooling (game-agnostic)
│   ├── laser_svg.py                   # VisiCut-safe SVG generator, vector text tracer,
│   │                                  # zero-double-cut joinery builders, CLI validator & splitter
│   └── preview_3d.py                  # Parametric Box3D, OBJ/MTL exporter, Z-buffer 3D renderer
├── docs/
│   └── epilog_visicut_guide.md        # Shared Epilog Mini 24 + VisiCut + ~3 mm plywood handbook
├── games/                             # Game-specific box designs & ready-to-cut SVGs
│   └── race-for-the-galaxy-arc1/      # Race for the Galaxy (2nd Ed + Arc 1 Expansions)
│       ├── cut_files/                 # Ready-to-cut production SVGs, annotated maps & cutting notes
│       ├── models_3d/                 # Wavefront OBJ/MTL 3D CAD models
│       ├── previews/                  # Rendered 3D comparison & lid engraving mockups
│       ├── viewer/index.html          # Standalone interactive WebGL 3D CAD & assembly viewer
│       ├── generate_box.py            # Parametric SVG generator (imports lib.laser_svg)
│       └── generate_3d.py             # Parametric 3D/OBJ/PNG generator (imports lib.preview_3d)
├── requirements.txt
└── LICENSE
```

---

## Games

| Game | Scope | Outer Size (`L × W × H`) | Planks (`450 × 300 mm`) | Cut Files | Interactive 3D Viewer |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Race for the Galaxy (Arc 1)](games/race-for-the-galaxy-arc1/)** | Base (2nd Ed) + New Worlds + TGS + RvI + Reserved BoW (all sleeved `67 × 93 mm`) | `170 × 122 × 105 mm` (`L+W+H = 397 mm`, `2.18 L`) | 2 × ~3 mm plywood | [cut_files/](games/race-for-the-galaxy-arc1/cut_files/) | [viewer/index.html](games/race-for-the-galaxy-arc1/viewer/index.html) |

---

## Quick Start (Ready-to-Cut Files)

If you just need the ready-to-cut SVGs, download them directly from the game's `cut_files/` folder (e.g., [`games/race-for-the-galaxy-arc1/cut_files/`](games/race-for-the-galaxy-arc1/cut_files/)) along with its `laser_cutting_notes.txt`.

Key VisiCut reminder (see [`docs/epilog_visicut_guide.md`](docs/epilog_visicut_guide.md) for full details):
- Always map by **`Stroke color`** (not generic "Map by Color"):
  - `Black (#000000)` → **Engrave** (Raster filled; engraves first)
  - `Red (#FF0000)` → **Cut** (Vector)
  - `Blue (#0066FF)` → **Ignore** (annotated reference SVGs only)
  - *(All SVGs also group shapes under `<g id="engrave">` and `<g id="cut">`, so **`Map by Group`** works too.)*

---

## Regenerating & Validating Files Locally

```bash
pip install -r requirements.txt

# Regenerate Race for the Galaxy SVGs & 3D previews
python games/race-for-the-galaxy-arc1/generate_box.py
python games/race-for-the-galaxy-arc1/generate_3d.py

# Validate any SVG against Epilog Mini 24 / VisiCut safety rules
python -m lib.laser_svg validate games/race-for-the-galaxy-arc1/cut_files/rftg_plank1.svg

# Optional: split a dual-color SVG into separate *_engrave.svg + *_cut.svg for legacy VisiCut
python -m lib.laser_svg split games/race-for-the-galaxy-arc1/cut_files/rftg_plank1.svg out_split/
```

---

## License

This project is licensed under the **Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)** — see [`LICENSE`](LICENSE) for the full legal text.

- **Free for Personal / DIY Use:** You are free to download, cut, build, modify, and share these designs and tools for personal, educational, and hobbyist use.
- **Attribution:** You must give appropriate credit (`horohoro`) and link back to this repository.
- **Commercial Use Restricted:** Selling physical boxes, kits, pre-cut parts, or using these designs/tools for commercial advantage or monetary compensation is **not permitted** without prior written approval. For commercial licensing inquiries, please contact `horohoro` via GitHub.

*Race for the Galaxy* and its expansion names are trademarks of Rio Grande Games; this project contains original fan-made storage box CAD files and no copyrighted game artwork or card content.
