---
description: Show the pictures of a part-grimoire page - the sigil, the unveiling, a talisman, or a rite.
argument-hint: "[page or chapter] [sigil | unveiling | talisman:<name> | rite:<key>]"
allowed-tools: Read, Glob, mcp__plugin_part-grimoire_part-grimoire__view, mcp__plugin_part-grimoire_part-grimoire__read_page
---

Show the pictures of a part-grimoire page for these arguments: `$ARGUMENTS`

If the part-grimoire MCP tools are there, use the `view` tool to get each picture, and `read_page` with `parts: ["files"]` to list the pictures. Then show the pictures as in step 4.

1. Find the page folder from the first argument:
   - A folder with `colophon.json` is a page.
   - A folder with `rubric.toml` or `rubric.json` is a chapter. Its pages are the folders in `pages/` that have `colophon.json`. A chapter can have one page for each aspect. Use all the pages, unless the user names one.
   - With no argument, use the current folder in the same way.
   - If you find no page, tell the user to cast the chapter first with `/part-grimoire:cast`, and stop.
2. Find the pictures from the second argument. All the paths are in the `illuminations/` folder of the page:
   - `sigil`: `sigil.png`
   - `unveiling`: `unveiling.png`
   - `talisman:<name>`: `talismans/<name>.png`
   - `rite:<key>`: the file in `rites/` whose name ends in `-<key>.png`
   - No second argument: `sigil.png` and `unveiling.png`.
   - If a picture does not exist, list the pictures that the page has.
3. Open each picture with your file reader and look at it.
4. Show each picture to the user. If you have a tool that sends a file to the user, use it. If not, give the absolute path.
5. Write one short line for each picture: what it shows (for example, the exploded view of the rite `latch`).
