# Recipes: specialised generators

A recipe adds a command such as `/elkana-generate keychain ...` for one kind of object, with the questions,
proven dimensions and checks that object needs. It builds on `../reference/generate.md` and
`../reference/design-rules.md`: everything there still applies (ask first, one-piece printing, supports where needed, print orientation,
colours, plates, STL delivery).

## Add one

1. Create `recipes/<name>.md` (the command word, lowercase, e.g. `keychain.md`, `clicker.md`).
2. Use this outline:

```markdown
# <Name> recipe

Command: `/elkana-generate <name> [description]`

## Questions (each with a recommended default)
- ...

## Proven defaults
- sizes, tolerances, mechanism details that are known to print and work

## Build
- preferred tool (OpenSCAD/Layerling) and why; template file if any (put .scad templates in ../templates/)

## Checks
- what must be verified for this object (e.g. the clicker's spring travel, the keyring hole wall ≥ 2 mm)
```

3. Add a row to the routing table in `../SKILL.md` and to `../reference/help.md` ("Commands").
4. Run `/elkana-generate install` again to copy the updated skill into Claude Code and Codex.
