# convert: picture of a character to a print-ready outlined SVG

`/elkana-generate convert <image> [size] [what it's for]`

Any picture of any character the user provides becomes **black outlines on a transparent background**,
at a real millimetre size, with lines wide enough to print. This is not a new design: skip the concept
previews, the CAD questions, the 3MF and the product package.

## 1. Get the picture and the size

- Use the file path of the attached or named picture. If you can see a picture but have no path to it, ask
  the user to save it and give the path.
- Size = the longest side of the drawing in mm. Take it from the request ("for my 34 mm keycap"); when it
  goes on an existing part, measure that part and leave a margin of at least 1 mm. Otherwise ask once,
  with 40 mm as the default.

## 2. Convert

```
<python> <tools>/outline.py <image> <name> --size <mm>
```

Line width defaults to 1.5 x the nozzle (0.6 mm on a 0.4 mm nozzle) and the smallest wanted gap to
1.25 x the nozzle (0.5 mm). Never go below 0.5 mm line width unless the user asks for thinner.

| Option | Use it when |
|---|---|
| `--detail low` / `high` | too busy / features missing |
| `--mode lines` / `colour` | auto picked wrong (line drawing vs coloured picture) |
| `--background keep` | the cut-out lost part of the character |
| `--no-silhouette` | the extra line around a coloured character isn't wanted |
| `--line 0.8` | the user wants bolder lines |
| `--edits edits.json` | add, erase or redraw strokes (format below) |

Files go to `<root>/SVG/<name>/`: `<name>.svg` (the deliverable), `<name>.png` (transparent) and
`<name>_check.png`.

## 3. Check it against the picture (always)

Open `<name>_check.png` and compare feature by feature: **eyes, pupils, eyebrows, nose, mouth, teeth,
ears, hair, scars, accessories, outline of the body**. A missing nose or detail is a failure even when
the numbers look good. Zoom in where the drawing is dense.

- **Feature missing or broken:** add it with `--edits`, reading coordinates from the blue mm grid, and run
  again.
- **Red areas (tight gaps)** can fill in when printed. In order of preference: a larger `--size`, if the
  part allows; erase and redraw the crowded lines further apart; drop a purely decorative line, and say
  which. Don't remove a facial feature to win space. Small red wedges where two lines meet are fine.
- **The automatic trace doesn't look like the character** (photo, 3D render, soft shading, busy scene):
  redraw it yourself. Run `--mode draw --edits edits.json` and put every stroke in the JSON, following the
  picture's proportions. Tell the user it was redrawn by hand.

```json
{
 "erase": [[[x,y],[x,y],[x,y]]],
 "add":   [{"points": [[x,y],[x,y],[x,y]], "width": 0.6, "closed": false}],
 "fill":  [[[x,y],[x,y],[x,y]]],
 "dots":  [{"at": [x,y], "d": 1.2}]
}
```

Coordinates are mm from the top-left. `erase` runs first. Widths below the line width are raised to it.
Keep the edits file next to the output so a later change starts from it.

## 4. Deliver

Send the SVG, the transparent PNG and the check picture. Say in a few lines: drawing size, line width,
what you added or redrew by hand, and any tight spots left. The SVG imports at true size into Layerling,
OpenSCAD (`linear_extrude(1) import("name.svg");`) and Bambu Studio.
