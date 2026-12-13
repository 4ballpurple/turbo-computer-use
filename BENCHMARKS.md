# Benchmarks

How much faster is Claude with the skill? Each task below was done twice by the same agent on the same PC: once the default way, once following [`SKILL.md`](SKILL.md). Raw data: [`benchmarks/results.csv`](benchmarks/results.csv).

## Method

- **Agent**: Claude (Opus 5.5) in the Code tab of the Claude desktop app, with computer use and Claude in Chrome.
- **Without the skill**: the default approach (screenshots, clicks, typing), without the skill's rules or scripts.
- **With the skill**: following `SKILL.md` and using its scripts.
- **Time**: from the first to the last tool call of the task, measured by a stopwatch script.
- **Tokens**: growth of the conversation's context during the task.
- **Tool calls and screenshots**: counted from the transcript (a reduced screenshot or a zoom counts as one).
- **Setup**: one Windows 11 PC (French interface, 1920×1080 at 100%); Chrome and test windows closed between runs; 13 December 2026.

Limits: one run per task, and the agent knew which run was which. The numbers are indicative, not a statistical study.

## Ten everyday tasks

Tasks that succeeded both without and with the skill, sorted by time saved.

| Task | Time without | Time with | Change | Tool calls | Tokens | Screenshots |
|---|---:|---:|---:|---:|---:|---:|
| B1 · Write a shopping list to a text file | 48.1 s | 0.1 s | −99.8% | 8 → 1 | n/a → ~300 | 3 → 0 |
| B6 · Crop an image to a square | 46.7 s | 0.1 s | −99.8% | 9 → 1 | 11,104 → ~400 | 2 → 0 |
| A1 · Tomorrow's weather on Google | 111.7 s | 27.2 s | −76% | 7 → 5 | 8,257 → 4,619 | 2 → 2 |
| A4 · Compare a price on two shops | 110.8 s | 38.3 s | −65% | 26 → 10 | 22,814 → 11,374 | 10 → 1 |
| B2 · Chained calculation in Calculator | ≈ 75 s | 32.1 s | ≈ −57% | 8 → 3 | 8,619 → 3,665 | 4 → 0 |
| A3 · Car vs transit time on Google Maps | 33.8 s | 19.6 s | −42% | 10 → 3 | 9,296 → 2,643 | 3 → 0 |
| C4 · Summarize a web page into a text file | 24.6 s | 17.5 s | −29% | 7 → 3 | 9,812 → 4,192 | 3 → 0 |
| A2 · Play a channel's most viewed video | 49.4 s | 36.5 s | −26% | 15 → 6 | 15,521 → 4,254 | 7 → 1 |
| A5 · Fill in and send a web form | 41.0 s | 36.6 s | −11% | 13 → 5 | 11,020 → 5,062 | 3 → 0 |
| C1 · Copy a web table to a CSV file | 23.3 s | 33.3 s | +43% | 6 → 4 | 12,354 → 3,253 | 2 → 0 |
| **Total** | **564.4 s** | **241.3 s** | **−57%** | **109 → 41** | **108,797 → 39,462**¹ | **39 → 4** |

¹ Over 9 tasks: B1's token count without the skill was lost to a context compaction. B2 without the skill is about 75 s because a pause was excluded. Values marked ~ are approximate.

What made the difference:

- **Files and images** (B1, B6, and B4 below): one PowerShell or Python command instead of driving Notepad, Photos or File Explorer with the mouse.
- **Websites** (A1 to A5, C4): going straight to the right URL, reading the page as text or with a short JavaScript call instead of full-size screenshots, and doing clicks, typing and waits in one `browser_batch`.
- **Desktop apps** (B2): `uia.ps1` presses the buttons by name and reads the result through UI Automation.
- **C1 got slower** with the first version: a first JavaScript clean-up of the table cut real letters and had to be redone. `tableau_web.py` replaced it (see below).

## Other tasks

| Task | Without the skill | With the skill |
|---|---|---|
| B4 · Sort 30 files into folders by type | Not feasible: File Explorer is click-only for computer use (no typing, no drag and drop) | 0.2 s, 1 PowerShell command |
| B3 · Turn on dark mode, then restore | Blocked after 34.8 s: the setting was greyed out on the test PC | Not run |
| C3 · Download an image and set it as wallpaper, then restore | Not done: a third-party wallpaper app was in control, so restoring the original wallpaper could not be guaranteed | Not done, same reason |

Skipped: a Gmail draft (A6) and an event created from an email (C2), because no mail account was used for the tests, and Spotify (B5), which was not available to computer use.

## Improved version: three tasks run again

| Task | Without | First version | Now | What changed |
|---|---:|---:|---:|---|
| B2 · Chained calculation in Calculator | ≈ 75 s | 32.1 s · 3 calls · 3,665 tokens | **9.4 s · 1 call · 1,382 tokens** | `uia.ps1 -Lancer -Steps -Lire`: launch, 21 buttons and the result in one command, using AutomationIds |
| C1 · Copy a web table to a CSV file | 23.3 s | 33.3 s · 4 calls · 3,253 tokens | **7.9 s · 1 call · 1,836 tokens** | `tableau_web.py`: no browser at all, identical CSV |
| A4 · Compare a price on two shops | 110.8 s | 38.3 s · 10 calls · 11,374 tokens | 136.0 s · 6 calls · 15,948 tokens | A worse result: the new JavaScript price reader was fixed three times during the task |

The A4 regression became a rule in `SKILL.md`: never tune a page reader during a real task; if the tested reader is not enough, fall back to `find` or one reduced screenshot.

## Gemini to Paint

Claude asks Gemini for a flat image, then reproduces it in Paint.

| Run | Without the skill | With the skill |
|---|---|---|
| Simple drawing | 198 s · 78 tool calls · 19 full-size screenshots · 2 errors | **90 s · 4 tool calls · 3 reduced screenshots · 0 errors** |
| Landscape (mountains, house, tree, lake, sun, clouds) | 322 s · 125 tool calls · 64,200 tokens · 79.8% pixel match | **158 s · 19 tool calls · 20,100 tokens · 87.6% pixel match** |

The timed landscape run used an earlier shape analysis that missed triangles: the mountains and the roof came out as stacks of circles (152 strokes). The current analysis of the same image finds 14 shapes, drawn in 21 strokes, with triangles; it has not been timed yet.

| Timed run with the skill (earlier analysis) | Current analysis of the same image (preview) |
|:---:|:---:|
| <img src="assets/paint-with.png" width="220" alt="Drawing of the timed run, mountains and roof as stacks of circles"> | <img src="assets/paint-analysis-now.png" width="220" alt="Current analysis, triangles for the mountains and the roof"> |
| 152 strokes · 87.6% pixel match | 21 strokes · 86.8% pixel match |

Pixel match barely moves because the circles covered about the same area; what changed is the shapes.

Drawing alone, once `analyse_image.py` and `dessine.ps1` existed: 9 strokes in 8.4 s for 91.6% pixel match, against 52 actions and about 40 s by eye for 86%.

Pixel match is measured by `ressemblance.py`: the share of pixels whose color is close to the reference (RGB distance under 50), on the same square crop of both images.
