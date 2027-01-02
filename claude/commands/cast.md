---
description: Scry and cast a part-grimoire chapter, then show the sigil, the unveiling, the cost, and the warnings.
argument-hint: "[chapter] [cast options]"
allowed-tools: Bash(part-grimoire scry:*), Bash(part-grimoire cast:*), Read, mcp__plugin_part-grimoire_part-grimoire__scry, mcp__plugin_part-grimoire_part-grimoire__cast, mcp__plugin_part-grimoire_part-grimoire__read_page, mcp__plugin_part-grimoire_part-grimoire__view
---

Cast the part-grimoire chapter for these arguments: `$ARGUMENTS`

The first argument is the chapter folder. If there is no argument, use the current folder. Give the other arguments to `part-grimoire cast` unchanged (for example `--force`, `--aspect AXIS=VALUE`, or `--no-manifest`).

Use the `grimoire` skill for the terms and the page layout. If the part-grimoire MCP tools are there, use the `scry`, `cast`, `read_page`, and `view` tools in place of the shell commands and the file reader.

1. Run `part-grimoire scry <chapter>`. If it fails, show the `ERROR:` line, give the correction from the references `blood.md`, `troubleshooting.md`, and `familiar.md` of the skill, and stop. If a reagent has no price, tell the user and continue.
2. Run `part-grimoire cast <chapter> <other arguments>`. Find each page on a line `page: <path>`. If the cast says that the spell is already cast, the inputs did not change. Tell the user that `--force` casts again.
3. For each page, read `build.json`, `bom.json`, `images/thumbnail.png`, and `images/exploded.png`. A page with no rites has no unveiling.
4. Look at the pictures. If an item hides another item, tell the user and suggest `part-grimoire divine`.
5. Show the sigil and the unveiling to the user. If you have a tool that sends a file to the user, use it. If not, give the absolute paths.
6. Report in a short list for each page:
   - the page path and the spell path,
   - the reagent total and the reagents with no price,
   - the print time, the filament weight, and the plates from `slice` in the colophon, if the page has them,
   - each item of `warnings` in the colophon.
