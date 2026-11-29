# Plan: a Claude integration for part-grimoire

Status: phase 1 is in `claude/`. Phase 2 is in `src/partgrimoire/mcp.py`, and phase 3 is in `src/partgrimoire/viewer.py`.

## The recommendation

Make one Claude Code plugin, `part-grimoire`, in this repository. The repository is also its marketplace. Build it in two phases:

1. **Phase 1: a skill and two commands.** The skill teaches Claude how to inscribe, edit, scry, cast, and read a chapter with the CLI that exists. This phase has no new Python code.
2. **Phase 2: an MCP server in the PyPI package.** `part-grimoire mcp` starts a stdio MCP server. The plugin declares it. The same server also works in Claude Desktop without the plugin.

Do not make a mod now. A mod can show a pane beside the chat, but the desktop app has no image element for a mod (see [The mod](#4-a-claude-mod)). For a visual panel, an MCP App in phase 3 is a better choice, because Claude Desktop and claude.ai show it (see [Phase 3](#phase-3-optional-an-mcp-app-viewer)).

The reasons:

- Claude Code has a shell and can read PNG files. Thus a skill that knows the commands and the file layout of a page gives about 80% of the value for one day of work.
- An MCP server gives Claude structured data (JSON for reagents, colophon, and scry) and pictures in the tool result. It is also the only form that works in Claude Desktop and claude.ai, which have no shell.
- A plugin puts the skill, the commands, and the MCP server in one install. The user types one line.

## The four forms

| | Skill | MCP server | Plugin | Mod |
| --- | --- | --- | --- | --- |
| What it is | `SKILL.md` and reference files. Claude loads it when the task fits. | A program that gives Claude typed tools, resources, and prompts. | A folder that bundles skills, commands, agents, hooks, and MCP servers. | A plugin with a TypeScript hooks module that changes the Claude Code interface. |
| Where it works | Claude Code. Claude.ai and the API also accept uploaded skills, but there the skill has no local CLI. | Claude Code, Claude Desktop, and other MCP clients. | Claude Code only. | Claude Code only (terminal, desktop app, VS Code). |
| Inscribe, cast, divine, augur | Yes, through the shell. | Yes, as tools. | Yes, through the skill or the MCP server. | Only through its own tool or command code. |
| Read the page | Yes. Claude reads the files. | Yes, as JSON tool results. | Yes. | Not the job of a mod. |
| Show the sigil and the exploded views | Claude can see a PNG with its file reader. The user sees it only if the client shows files. | Claude sees a PNG in a tool result. An MCP App can show an interactive viewer to the user in Claude Desktop and claude.ai. | Yes, from the MCP server. | Terminal: yes, with `Image`. Desktop app: no `Image` element. |
| Cost to build | About one day. | About three to five days. | The parts, and about half a day for the manifest and marketplace. | About three to five days, in TypeScript. |
| Cost to keep | Low. Update the text when the CLI changes. | Medium. Tool schemas must follow the Python API. | The sum of its parts. | High. The mod API is new and changes with Claude Code. |
| Install | Copy to `~/.claude/skills/`, or install the plugin. | `claude mcp add`, or install the plugin. | `/plugin marketplace add`, then `/plugin install`. | Same as a plugin. |

### 1. A Claude Code skill

A skill is a folder with `SKILL.md`. The frontmatter gives a `name` and a `description`. Claude reads only the description until a task fits. Then it reads the body, and it reads the reference files only when it needs them.

What the skill holds:

- The workflow: `augur`, then `inscribe`, then edit the rubric and the incantation, then `scry`, then `cast`, then read the page.
- The page layout from [page.md](../page.md), so that Claude knows where `sigil.png`, `unveiling.png`, `colophon.json`, and `reagents.json` are.
- The grimoire terms from [glossary.md](../glossary.md), so that Claude uses the same words as the user.
- Short references for [rubric.md](../rubric.md), [incantation.md](../incantation.md), [reagents.md](../reagents.md), and [scrying.md](../scrying.md). The wheel does not include `docs/`, so the skill must carry its own copies. A script can make them from `docs/` at release time.
- Rules: run `scry` before `cast`, because `scry` is fast and shows the reagent cost. After `cast`, look at `sigil.png` and `unveiling.png`. Report the `warnings` in `colophon.json`.

Limits:

- The shell output of `cast` is long text. Claude must find the page path in it (`page: <dest>`).
- `scry` and `augur` print text, not JSON.
- In claude.ai and the API, an uploaded skill can not run the local CLI. The CLI must have OCCT, OpenGL, and Bambu Studio on the computer of the user.
- Claude.ai and the API accept only six frontmatter keys (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`). Keep the description under 200 characters, so that one `SKILL.md` works in all places.

### 2. An MCP server

Add a `mcp` extra to the package: `part-grimoire[mcp]`, with the official `mcp` Python SDK (FastMCP). Add a subcommand `part-grimoire mcp` that starts a stdio server. The server calls the Python API in the same process. It does not start the CLI.

How it uses the Python API:

| Tool | Python API |
| --- | --- |
| `cast` | `partgrimoire.cast.cast(path, out, force, renderer, allow_mesh, aspect_filter, manifest, auto, log=...)`. The `log` argument collects the progress lines and sends them as MCP progress or log messages. |
| `divine` | `partgrimoire.cast.divine(path, use_jev, everything, aspect_filter, renderer, log=...)`. It returns the path of `visions.toml`. |
| `scry` | `partgrimoire.api.scry(path)`: the old body of `cmd_scry`, which now returns data. The CLI prints that data. |
| `augur` | `partgrimoire.api.augur()`: it returns rows `{ok, what, detail, required}`. |
| `lore` | `partgrimoire.api.lore(kind, printer)`. |
| `inscribe` | `partgrimoire.api.inscribe(folder, name)`. |

A cast is slow: it renders pictures and can start Bambu Studio. The SDK runs each tool in a worker thread, so the server stays responsive. Use the seal: a second `cast` with no change returns at once.

Limits:

- The dependencies are large (OCCT, moderngl). `uvx` can start the server, but the first start is slow. A user who ran `install.sh` already has a venv. The plugin can use the `part-grimoire` command from `PATH`.
- Bambu Studio (the familiar) must be on the computer. `augur` tells the user if it is not.
- A tool result that holds a large image costs context, and the image counts against `MAX_MCP_OUTPUT_TOKENS` in Claude Code. Send a small copy of each picture (for example 512 px). Give the file path for the full picture.
- Claude Code shows the image to Claude. The docs do not say what the user sees in the tool row. Test this in phase 2.
- STL, STEP, and ZIP files are not images. Return their paths, not their bytes.
- A Claude Desktop Extension (`.mcpb`) is a one-click install, but the docs recommend Node. Also, the docs say that the directory of `.mcpb` files will close. Do not make one. Use the plain config entry.

### 3. A Claude Code plugin

A plugin is a folder with `.claude-plugin/plugin.json`. The manifest must have a `name`. All other fields are optional. It can hold `skills/`, `commands/`, `agents/`, `hooks/hooks.json`, `.mcp.json`, output styles, and a `bin/` folder of executables. In `.mcp.json`, `${CLAUDE_PLUGIN_ROOT}` gives the plugin folder. A marketplace is a `.claude-plugin/marketplace.json` file in a Git repository, with `name`, `owner`, and `plugins`. One repository holds the plugin and its marketplace: a plugin entry gives a relative `source`. A plugin name must not start with `claude-` or `anthropic-`.

The user installs it with two lines in Claude Code:

```text
/plugin marketplace add Spikeon-Studio/part-grimoire
/plugin install part-grimoire@spikeon-studio
```

`spikeon-studio` is the proposed `name` in `marketplace.json`.

The plugin does not install the Python package. The user installs `part-grimoire` with `install.sh` or `pip` first. The skill tells Claude to run `part-grimoire augur` if the command is missing.

### 4. A Claude mod

A mod is a plugin with a TypeScript hooks module (`hooks/register.tsx`). A mod can do these things:

- Open a pane adjacent to the chat.
- Add a row above the prompt, or change the row of a tool call.
- Add a slash command or a status line entry.
- Add a tool that the model calls.

What a mod can not do well here:

- The terminal surface has an `Image` element. The desktop surface has `Svg` but no `Image`. Thus a pane of cast pictures works in a terminal that shows pictures (kitty, Ghostty, iTerm2, WezTerm), but not in the desktop app.
- The mod module has no Node and no DOM. It reads files and starts processes through the `$.fs` and `$.process` interfaces of the engine.
- The mod API is new. Each Claude Code release can change it, so the cost to keep it is high.
- A mod works only in Claude Code. It does not help a Claude Desktop user.

A good use of a mod later: a pane that shows `sigil.png` and the rite pictures of the last cast, and updates after each `cast`. It reads the same page files, so it needs nothing new from part-grimoire.

## The proposed plugin

### The layout in this repository

```text
.claude-plugin/
  marketplace.json         name: spikeon-studio, one entry: part-grimoire, source: ./claude
claude/
  .claude-plugin/plugin.json
  skills/grimoire/
    SKILL.md
    references/            rubric.md, incantation.md, reagents.md, scrying.md, page.md, glossary.md
  commands/
    cast.md
    show.md
  .mcp.json                phase 2
src/partgrimoire/
  mcp.py                   phase 2: the MCP server
```

Keep the plugin in a subfolder, so that the marketplace can point at it and the Python package stays as it is.

### Phase 1: the skill and the commands

| Name | Kind | What it does |
| --- | --- | --- |
| `grimoire` | Skill | Teaches the workflow, the page layout, the terms, and the rubric and incantation rules. Claude loads it when the user talks about a chapter, a rubric, an incantation, or a cast. |
| `/part-grimoire:cast [chapter]` | Command | Runs `part-grimoire scry`, then `part-grimoire cast`. Then it reads `colophon.json` and shows the sigil, the unveiling, the reagent cost, the print time, and the warnings. |
| `/part-grimoire:show [page] [picture]` | Command | Shows one picture of a page: `sigil`, `unveiling`, `talisman:<name>`, or `rite:<key>`. With no picture, it shows the sigil and the unveiling. |

No hooks in phase 1. A hook that runs `scry` after each edit of an incantation is possible, but it is slow for a large chapter.

### Phase 2: the MCP server tools

All tools take paths on the local computer. The names start with the server name in Claude, for example `mcp__part-grimoire__cast`.

| Tool | Input | Output |
| --- | --- | --- |
| `inscribe` | `folder`, `name?` | The paths of `rubric.toml` and the incantation. |
| `scry` | `chapter` | JSON: title, version, engine, and for each aspect the talismans (exact or mesh, volume), the rites (item count), the reagent cost, and the reagents with no price. |
| `cast` | `chapter`, `aspects?`, `force?`, `renderer?`, `auto?`, `manifest?`, `allow_mesh?` | JSON for each page: the page path, the spell path, the warnings, and the slice data. Also a small sigil image of each page. |
| `divine` | `chapter`, `jev?`, `all?`, `aspect?`, `renderer?` | The path of `visions.toml` and the camera of each view. |
| `read_page` | `page`, `parts?` (`colophon`, `reagents`, `readme`, `files`) | The parts as JSON or text. |
| `view` | `page`, `picture` (`sigil`, `unveiling`, `talisman:<name>`, `rite:<key>`), `max_px?` | The picture as an MCP image, and its file path. |
| `augur` | none | The dependency rows and the result. |
| `lore` | `kind`, `printer?` | The names of the Bambu Studio profiles. |

The server has no resources. The wheel does not include `docs/`. In place of resources, the server gives a short text in its `instructions`: the steps and the terms. Claude Desktop users get the rules this way.

Notes from the build:

- The server uses the `mcp` SDK 2.x (`MCPServer`). The SDK 2.x sends other output on stdout to stderr while it serves. Thus a `print` or a subprocess can not break the protocol.
- The SDK hides the text of an unexpected error. The server sends the error text, because Claude needs it to fix a rubric or an incantation.
- `cast` returns a summary of each page, the last 40 log lines, and a sigil of 384 px.

The tool list follows the CLI one to one, and adds `read_page` and `view`. Thus the CLI, the Python API, and the MCP server use the same words.

### Install for each user

| User | Steps |
| --- | --- |
| Claude Code | Install part-grimoire (`./install.sh`). Then `/plugin marketplace add Spikeon-Studio/part-grimoire` and `/plugin install`. |
| Claude Desktop (phase 2) | Install part-grimoire. Add the server to the Claude Desktop config with the command `part-grimoire mcp`. |
| Other MCP clients (phase 2) | The same command. |

### The work for each phase

Phase 1:

1. Write `SKILL.md` and the reference files. Make the reference files from `docs/` with a script, and run it at release time.
2. Write the two commands.
3. Write `plugin.json` and `marketplace.json`.
4. Test the plugin with `claude --plugin-dir claude` on `examples/cable-clip`.
5. Add an install section to the README.

Phase 2:

1. Move the bodies of `cmd_scry`, `cmd_augur`, and `cmd_inscribe` into functions that return data. Keep the CLI output the same.
2. Write `src/partgrimoire/mcp.py` with FastMCP and add the `part-grimoire mcp` subcommand.
3. Add the `mcp` extra to `pyproject.toml`.
4. Add `.mcp.json` to the plugin.
5. Add tests that call each tool on `examples/cable-clip` with `--renderer soft` and no manifestation.

### Phase 3 (optional): an MCP App viewer

MCP Apps is an official MCP extension (`io.modelcontextprotocol/ui`). A tool points at a `ui://` resource, and the client shows that HTML in a sandboxed frame. The MCP docs list Claude and Claude Desktop as clients. They do not list Claude Code.

A `view` tool with an MCP App can show the sigil, the rite pictures, and the unveiling in one panel, with buttons for each rite. It can also show the STL of the bound form in a 3D viewer. This is the panel that a mod can not give in the desktop app, and it works for Claude Desktop users.

Do phase 3 only after phase 2 works. Check the client support again then, because the extension is new and has open bugs.

What phase 3 built:

| Tool | Seen by | What it does |
| --- | --- | --- |
| `show_page` | Claude | Opens the viewer (`ui://part-grimoire/page.html`) with the data of each page: the picture names, the reagent list, the warnings, and the slice data. Other clients get a text summary. |
| `page_picture` | The viewer only | Returns one picture as base64 PNG data. |
| `page_mesh` | The viewer only | Returns the bound form from `ritual/*.3mf` as one coloured mesh for each object. |

Notes from the build:

- The large data (pictures and meshes) goes only through the two app tools (`visibility: ["app"]`). Thus it does not go into the context of Claude.
- The viewer has no outside library and no network access. It speaks the postMessage protocol of the extension (protocol `2026-01-26`) by itself.
- The 3D view uses WebGL. If WebGL is not available (for example in a sandbox that blocks it), it draws the triangles on a 2D canvas. A frame of the cable clip takes about 4 ms on the 2D canvas.
- A drag turns the form by at least 1 degree for each pixel, and the view draws at most one frame for each display frame.
- The viewer uses the camera convention of the pictures: azimuth 0 looks from the front (-y), and z is up.
- Not tested in a real host yet. A test harness in a browser, which acts as the host, shows the pictures, the 3D form, and the reagent table.

## Open points

- The MCP server needs the `mcp` SDK, which is a new dependency. Keep it in an extra so that the CLI install does not change.
- `divine --jev` needs the Jev script on the computer. The tool must report clearly if the script is not there.
- The Docker image of the familiar has the name `bambu-studio-mcp`. If it already is an MCP server for Bambu Studio, the plugin can declare it as a second server. Check this before phase 2.

## Sources

Read on 2026-11-29:

- Plugin manifest: <https://code.claude.com/docs/en/plugins/manifest-reference.md>
- Plugin marketplaces: <https://code.claude.com/docs/en/plugins/marketplace-reference.md>
- Skills in Claude Code: <https://code.claude.com/docs/en/skills.md>
- Skills in claude.ai and the API: <https://claude.com/docs/skills/how-to.md>
- MCP in Claude Code: <https://code.claude.com/docs/en/mcp.md>
- Desktop Extensions: <https://claude.com/docs/connectors/building/mcpb.md>
- MCP Apps: <https://modelcontextprotocol.io/extensions/apps/overview>
- Mods: the `plugin-authoring` skill and the mod API types of Claude Code 2.1.330.
