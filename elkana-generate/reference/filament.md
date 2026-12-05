# Your filaments (`/elkana-generate filament`)

Records the filament spools the user actually has. Once set, **these are the only colours and materials the
AI suggests and uses** for every design (rule 5): in the colour recommendation, the preview, Layerling, and
the 3MF. Running the command again **updates** the list (add, remove, replace); it never starts from scratch
unless the user asks.

Stored in settings `filaments`, a list of spools:
`{"material": "PLA", "line": "Bambu PLA Basic", "colour": "Jade White", "hex": "#FFFFFF", "grams": 230, "note": "230 g left"}`
(`grams` = what's left on the spool, when known, e.g. from a screenshot of Bambu Handy's Filament Library).

## 1. Show what's set now

`<python> <tools>/elkana_config.py filament` (lists them numbered). If the list is empty, say colours
currently come from the filament brand's full range.

## 2. Ask

- **First time**: "Which filaments do you have? List material + colour (and brand/line if not
  `printer.filament_brand`), e.g. *PLA Basic: Jade White, Black, Cobalt Blue; PETG Basic: Black*." Plain text
  is easiest; a photo of the spools or the AMS screen works too if the client takes images.
  Optional per spool: nearly empty (note "low") so the AI avoids it for big parts.
- **Already set**: show the list and ask what changed: "add", "remove", "used up", or "replace the whole
  list". Apply only what they say.

## 3. Fill in and save

- Match each one to its real product name and colour in that brand's range (e.g. Bambu PLA Basic
  "Jade White"), and add its hex colour (table below; for others use the maker's swatch hex, or a close
  estimate and say so). If a colour name doesn't exist in that line, ask which they meant.
- Material is PLA / PETG / ABS / ASA / TPU ...; keep `printer.materials` in step: set it to the materials
  in the list (`elkana_config.py set 'printer.materials=["PLA","PETG"]'`).
- Save:
  - add: `<python> <tools>/elkana_config.py filament add '[{"material":"PLA","line":"Bambu PLA Basic","colour":"Jade White","hex":"#FFFFFF"}, ...]'`
  - remove: `... filament remove 3` (number from the list) or `... filament remove "PETG Black"`
  - replace all: `... filament clear`, then `add`
  (Windows: wrap the JSON in double quotes and escape the inner ones, or edit `config.json` directly.)

## 4. Confirm

Show the final list grouped by material, and one line on how it's used: "From now on I'll only suggest
these colours. Run `/elkana-generate filament` again when you buy or use up a spool."

## Using the list (every design)

- Colour picks (rule 5) come only from the list, in the material chosen for the design. If the design needs
  a material they don't have (e.g. heat → PETG), say so and recommend buying a specific spool, without
  silently using it.
- Compare the design's grams (from the 3MF slice) with the spool's `grams`: if a spool can't finish its
  parts, say so and suggest another colour or a fresh spool. Avoid spools marked "low" for big parts.
- After the user prints something, they can say so and you can lower that spool's `grams` (remove and re-add it).
- If no spool fits well (e.g. only one colour for a two-colour design), make it single-colour and say what
  an accent spool would add.
- Use the spool's hex in `colors` (OpenSCAD preview), in Layerling's object colours, and as `hex` in the
  design's print settings (the 3MF's filament colour).

## Bambu Basic hex colours

PLA Basic: Jade White #FFFFFF, Beige #F7E6DE, Light Gray #D1D3D5, Gray #8E9089, Dark Gray #545454,
Black #000000, Blue Grey #5B6579, Cocoa Brown #6F5034, Brown #9D432C, Red #C12E1F, Maroon Red #9D2235,
Orange #FF6A13, Pumpkin Orange #FF8E16, Yellow #F4EE2A, Sunflower Yellow #FEC600, Gold #E4BD68,
Bambu Green #00AE42, Mistletoe Green #3F8E43, Bright Green #BECF00, Turquoise #00B1B7, Cyan #0086D6,
Cobalt Blue #0056B8, Blue #0A2989, Purple #5E43B7, Indigo Purple #482960, Pink #F55A74, Hot Pink #F5547C,
Magenta #EC008C, Silver #A6A9AA, Bronze #847D48.
PETG Basic comes in fewer colours (check the colour exists): common ones are Black, White, Gray, Red, Blue,
Orange, Yellow, Green and translucent colours.
