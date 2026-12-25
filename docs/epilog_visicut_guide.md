# Epilog Mini 24 + VisiCut + ~3 mm Plywood Guide

Shared engineering baseline for all laser-cut board game boxes in this repository.

## 1. Material & Machine Baseline
- **Laser Cutter:** Epilog Mini 24 (`610 × 305 mm` bed)
- **Software:** VisiCut
- **Material:** `450 × 300 mm` ~3 mm craft plywood planks
- **Active Cut Bounds:** Keep cut layouts strictly within **`430 × 280 mm`** (~`10 mm` border on all sides to avoid warped plank edges and hold-down tape/magnets).
- **Real Thickness & Kerf:** Craft "3 mm" plywood varies by batch (**~2.6–3.0 mm**), and Epilog Mini 24 kerf is **~0.15 mm** (~`0.075 mm`/side):
  - Draw through-mortises at **`3.0 mm`** so thicker sheets never bind.
  - Draw through-tabs at **`2.9 mm`** so thinner sheets need at most a quick flush sand.
  - Maintain **`≥ 3.0 mm`** of solid wood web between adjacent mortises and edges.

## 2. Starting Settings (Epilog Mini 24, ~3 mm Plywood)
Prefer your laser cutter's calibrated 3 mm plywood preset first; test on a scrap corner if tuning manually:

| Operation | 30W | 40W | 50W–60W | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Vector Cut (`#FF0000`)** | Speed 12–16%, Power 100% | Speed 18–24%, Power 100% | Speed 25–35%, Power 100% | **500 Hz** reduces edge charring on plywood glue |
| **Raster Engrave (`#000000`)** | Speed 60–75%, Power 45–60% | Speed 70–85%, Power 40–55% | Speed 80–95%, Power 35–50% | **400–500 DPI**; keep power moderate on thin face veneer |

## 3. VisiCut SVG Conventions & Known Gotchas
- **Inline attributes only — unified on `Stroke color`** (no `<style>`, no `<text>`, no `<g transform>`):
  - Vector Cut: `fill="none" stroke="#FF0000" stroke-width="0.1"`
  - Raster Engrave: `fill="#000000" fill-rule="evenodd" stroke="#000000" stroke-width="0.01"`
  - Optional Reference Annotations: `fill="#0066FF" fill-rule="evenodd" stroke="#0066FF" stroke-width="0.01"` (map to **`Ignore`**)
- **VisiCut Color-Mapping Rule:** Never use generic **"Map by Color"** (VisiCut misclassifies `fill="none"` red lines as black). Because every operation carries a real inline **`Stroke color`**, always select **`Map by Stroke color`**:
  - `Black (#000000)` → **Engrave** (Raster filled)
  - `Red (#FF0000)` → **Cut** (Vector)
  - `Blue (#0066FF)` → **Ignore** (annotated SVGs only)
  - *(Zero `"none"` rows! Shapes are also grouped into `<g id="engrave">` then `<g id="cut">`, so **`Map by Group`** works as a 1-click alternative.)*
- **Zero Double-Cutting:** Perimeter mortises on base/tray floors are merged into a single continuous notched `<path>` so the laser never cuts the same edge twice.
- **Post-Cut Poke Check:** Cheap plywood glue spots occasionally leave hair-thin bridges. **Never move or lift the sheet before poking cut pieces with tweezers.** If stuck, set `Black → Ignore`, `Red → Cut`, and run a quick 2nd vector-only pass in place.

## 4. Flip-In-Place Double-Sided Engraving Jig
To engrave both sides of a lid or card divider with `~0.05 mm` precision without extra fixtures:
1. Note the exact VisiCut top-left `(X, Y)` job origin when cutting the front plank.
2. For asymmetric pieces (like a card divider with a tab on one edge), include a zero-double-cut **`3.0 mm` scrap relief notch** on its opposite edge so removing the tiny scrap leaves a 100% left-right symmetric hole.
3. Without moving the plank on the bed, pop out the piece, flip it **180° left-to-right** straight back into its own hole, load the companion `*_backside_engrave.svg` (whose two microscopic `0.15 mm` corner dots lock VisiCut's bounding box to the exact same `(0, 0)` origin), enter the exact same `(X, Y)` top-left position, and engrave!

## 5. Joinery Best Practices
- **Inset base tabs (zero 3D corner binding):** Keep outer wall bottom corners flat for `≥ 15 mm` so horizontal corner finger joints assemble into a rigid 4-wall ring first, then drop cleanly into floor mortises.
- **Right-handed 3D-to-SVG floor projection:** Because SVG `Y` increases downward while 3D `Y` increases toward the back, map floor parts via `y_svg = W_out - y_3d` so interior floor engravings face UP and align 1:1 with the mating walls.
- **Self-aligning lid rims:** Drop the hollow registration rim inside the assembled box top, dab glue on its top edge (2 mm back from the outer edge), and weight the lid plate flush over all 4 outer walls.
