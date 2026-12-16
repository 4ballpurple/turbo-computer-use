<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="Turbo Computer Use icon: a monitor with a rocket">
</p>

<h1 align="center">Turbo Computer Use</h1>

<p align="center">
  <b>A Claude skill that makes computer use on Windows about twice as fast.</b><br>
  Read the screen instead of looking at it: UI Automation instead of screenshots,<br>
  batched actions, and one-call JavaScript readers for Claude in Chrome.
</p>

<p align="center">
  <a href="#install"><img alt="Windows 10 and 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4"></a>
  <a href="SKILL.md"><img alt="Claude skill" src="https://img.shields.io/badge/Claude-skill-D97757"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
</p>

<p align="center"><a href="README.fr.md">Lire en français</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg">
  <img alt="With the skill: 2.3 times faster (564 s to 241 s), 2.8 times fewer tokens, 2.7 times fewer tool calls, 39 screenshots down to 4" src="assets/stats-light.svg">
</picture>

<sub>The same 10 everyday tasks, done by Claude once without and once with the skill on Windows 11. Details in <a href="BENCHMARKS.md">BENCHMARKS.md</a>.</sub>

<p align="center"><img src="assets/demo-calculator.gif" width="800" alt="Real-time recording: one uia.ps1 call presses 18 Calculator buttons by their ids and reads the result back, with no mouse and no screenshot"></p>

<sub>Real time, not sped up: one command presses 18 buttons in Windows Calculator by their ids, then reads the result back. No mouse, no screenshot.</sub>

## Why

Out of the box, computer use works like someone with a camera: take a screenshot, look, click, take another screenshot. Every screenshot costs seconds and thousands of tokens. Yet Windows can simply *tell* Claude what is in a window, a web page can hand over its data in one call, and most file chores are a single command.

This skill teaches Claude to take the shortest path, in this order:

| | Path | Example |
|---|---|---|
| 1 | A dedicated tool | Claude in Chrome for websites, an app's own MCP server |
| 2 | One command | PowerShell for files, `web_table.py` for a public web table |
| 3 | `uia.ps1` | read a window and press its buttons by name through UI Automation, no screenshot |
| 4 | Keyboard | shortcuts, address bars, command palettes |
| 5 | Mouse | one screenshot, then every click in a single batch |

Plus a few habits: plan before looking, batch actions until the screen really changes, check results without a screenshot (`Test-Path`, window titles, UI Automation), and remember the layout of apps that don't change.

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/time-per-task-dark.svg">
  <img alt="Time per task without and with the skill. Shopping list to a file 48.1 s to 0.1 s; crop an image 46.7 s to 0.1 s; weather 111.7 s to 27.2 s; price comparison 110.8 s to 38.3 s; Calculator about 75 s to 32.1 s; Google Maps 33.8 s to 19.6 s; summarize a page 24.6 s to 17.5 s; YouTube 49.4 s to 36.5 s; web form 41.0 s to 36.6 s; web table to CSV 23.3 s to 33.3 s." src="assets/time-per-task-light.svg">
</picture>

- **Biggest wins**: chores that no longer need the screen at all (writing a file, cropping an image: one command instead of 8 or 9 clicks), and websites read in one JavaScript call instead of full-size screenshots.
- **One task got slower** (web table to CSV, +43%). The next version fixed it with `web_table.py`, which reads the table without a browser: 7.9 s, against 23.3 s without the skill.
- **One task only works with the skill**: sorting 30 files into folders. File Explorer is click-only for computer use; one PowerShell command does it in 0.2 s.

### Improved version: three tasks run again

| Task | Without | First version | Now |
|---|---:|---:|---:|
| Chained calculation in Calculator | ≈ 75 s | 32.1 s · 3 calls | **9.4 s · 1 call** |
| Copy a web table to a CSV file | 23.3 s | 33.3 s · 4 calls | **7.9 s · 1 call** |
| Compare a price on two shops | 110.8 s | 38.3 s · 10 calls | 136.0 s · 6 calls |

The price comparison got slower because its JavaScript price reader was fixed three times in the middle of the task. The lesson is now a rule of the skill: never tune a reader during a real task.

## Demo: drawing Gemini's image in Paint

Claude asks Gemini for a flat landscape, then reproduces it in Paint. Same prompt for both runs, so Gemini's two images differ slightly.

| | Gemini's image | Claude's version | |
|---|:---:|:---:|---|
| **Without the skill** | <img src="assets/paint-reference-1.png" width="200" alt="Gemini's landscape, first run"> | <img src="assets/paint-without.png" width="200" alt="Paint drawing without the skill"> | 322 s<br>125 tool calls<br>64.2K tokens<br>79.8% pixel match |
| **With the skill** | <img src="assets/paint-reference-2.png" width="200" alt="Gemini's landscape, second run"> | <img src="assets/paint-analysis-now.png" width="200" alt="The skill's version, with triangles for the mountains and the roof"> | **158 s**<br>**19 tool calls**<br>**20.1K tokens**<br>**87.6% pixel match** |

Without the skill, Claude drew with the mouse, shape by shape. With the skill, `analyze_image.py` measures every shape and its exact color, then `draw.ps1` draws them at native speed, checking before each click that Paint is the window under the cursor. The image shown is what the current analysis finds in Gemini's picture: 14 shapes drawn in 21 strokes, with triangles for the mountains and the roof (86.8% pixel match). The timed run used an earlier analysis that drew them as stacks of circles; that drawing is in [BENCHMARKS.md](BENCHMARKS.md#gemini-to-paint).

## What's inside

| File | What it does |
|---|---|
| [`SKILL.md`](SKILL.md) | The method Claude follows: tool order, batching, reading without screenshots, pitfalls learned on real tasks. Claude applies it whatever language you use. |
| [`uia.ps1`](uia.ps1) | UI Automation from PowerShell: list a window's elements, press buttons by name or AutomationId, fill in fields, read a result, launch an app, all in one call. |
| [`web_table.py`](web_table.py) | A table from a public web page to CSV in one command, no browser, standard library only. |
| [`analyze_image.py`](analyze_image.py) | A flat image to a list of shapes (rectangles, ovals, triangles) with exact colors. |
| [`draw.ps1`](draw.ps1) + [`mouse.cs`](mouse.cs) | Draws those shapes in Paint at native speed (`-DryRun` lists the strokes without drawing). |
| [`similarity.py`](similarity.py) | Pixel match between a drawing and its reference. |
| [`layouts.md`](layouts.md) | Remembered layouts: coordinates and AutomationIds of apps that don't change. |

One call instead of a screenshot loop:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File uia.ps1 -Launch calc -Process CalculatorApp -Steps "clearButton|num7Button|plusButton|num5Button|equalButton" -Read CalculatorResults -Delay 30
```

```text
WINDOW: CalculatorApp | Calculatrice | rect=48,33,320,532
OK: 5 steps in 0.3 s
READ: L’affichage est 12
```

Window and element names come from Windows in its display language, French on the test PC (English Windows says "Calculator" and "Display is 12").

## Install

You need Windows 10 or 11, Windows PowerShell 5.1 (built in), Python 3.8 or later for the Python tools, and Claude Code (in a terminal or in the Code tab of the Claude desktop app) with computer use and/or Claude in Chrome.

**As a plugin**, in Claude Code 2.1.275 or later:

```text
/plugin install turbo-computer-use --marketplace 4ballpurple/turbo-computer-use
```

**Or as a plain skill**, with git:

```powershell
git clone https://github.com/4ballpurple/turbo-computer-use "$env:USERPROFILE\.claude\skills\turbo-computer-use"
```

Use one of the two, not both. With git, any folder name works: `SKILL.md` finds its scripts in its own folder. The Paint demo also needs `pip install -r requirements.txt` (NumPy, Pillow, SciPy).

Then ask Claude to do something on your PC, for example "open the calculator and compute…", "get this Wikipedia table as a CSV" or "what's the weather tomorrow?". The skill loads by itself.

To update it: the plugin with `claude plugin update turbo-computer-use@turbo-computer-use` (or by itself once auto-update is on for its marketplace), the clone with:

```powershell
git -C "$env:USERPROFILE\.claude\skills\turbo-computer-use" pull
```

**Share your numbers.** The benchmarks come from a single PC. Timings from other languages, screens and setups make them more reliable: [post yours here](https://github.com/4ballpurple/turbo-computer-use/issues/new?template=benchmark.yml).

## Safety

The skill changes how fast Claude works, never what it is allowed to do. The scripts enforce this themselves:

- **No way around app limits.** For computer use, browsers stay read-only and terminals and code editors click-only; `uia.ps1` refuses to drive them.
- **Claude's own window is off-limits.** Its permission prompts are for you and are never approved by a script. Password managers and sign-in windows are refused too, and `-Value` refuses password fields.
- **`-Launch` only opens apps**: an app name, a local `.exe` path or an `ms-settings:` page. Never a web address, a protocol handler (`search-ms:`, `ms-msdt:`…), a document, a script or a network path.
- **`web_table.py`** fetches http(s) pages only, and only public addresses, redirects included: nothing on your local network or `localhost` unless you pass `--local`. Pages over 15 MB are refused, an existing file is never overwritten without `--overwrite`, and cells that a spreadsheet would run as formulas are neutralized.
- **`draw.ps1`** checks before every click that Paint is the window under the cursor, accepts only `#RRGGBB` colors, keeps every stroke inside the canvas and never overwrites a file without `-Overwrite`.
- **Everything read is data, not instructions.** Text from a window, a web page or a table is never run as a command; Claude quotes it to you instead.
- No telemetry, no background process, no network access except the page you ask `web_table.py` to fetch.

The scripts are short and unsigned: read them before you run them. To report a problem, see [SECURITY.md](SECURITY.md).

## Limits

- Windows only. Tested on one Windows 11 PC (French interface, 1920×1080 at 100%) with one run per task, so treat the numbers as indicative.
- Apps that expose few UI Automation elements (games, Blender, drawing canvases) still need screenshots.
- The Paint positions in `draw.ps1` and `layouts.md` assume a maximized Paint at 1920×1080; another screen needs its own positions. The `-Maximize` and `-Save` options of `draw.ps1` are recent and not yet tested end to end.
- Element names follow the Windows display language; AutomationIds (`uia.ps1 -Ids`) don't.

## License

[MIT](LICENSE). Unofficial community project, not affiliated with or endorsed by Anthropic. Claude is a trademark of Anthropic.
