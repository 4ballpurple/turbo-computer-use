# Security

## Reporting a vulnerability

Please report it privately through GitHub: on this repository, open **Security**, then **Report a vulnerability**. Please don't open a public issue for a security problem.

## Security model

The skill changes how fast Claude works on your PC, never what it is allowed to do. Claude's usual limits still apply (no passwords, no payments, asking before sending, buying or deleting), and the scripts add their own checks.

**`uia.ps1`** drives desktop apps through Windows UI Automation: it can press, select, toggle and expand elements, and set a field's value, as you could with the mouse, within your own user rights. Windows prevents it from driving elevated (administrator) windows. It refuses:

- browsers, terminals and code editors, which stay read-only or click-only for computer use;
- Claude's own window, so that a permission prompt is never approved by a script;
- password managers and sign-in or credential windows;
- password fields, for `-Value`;
- with `-Lancer`, anything other than an app name, a local `.exe` path or an `ms-settings:` page: no web addresses, protocol handlers, documents, scripts, shortcuts or network paths.

**`tableau_web.py`** is the only script that uses the network. It sends a single GET request to the http(s) address you give it and follows redirects only to public addresses: anything on your local network, `localhost` or link-local addresses (such as cloud metadata services) is refused unless you pass `--local`. It refuses pages over 15 MB, writes only `.csv` files, never overwrites an existing file without `--ecraser`, and prefixes with `'` any cell that a spreadsheet would run as a formula.

**`dessine.ps1`** checks before every click and drag that Paint is the window under the cursor, and stops otherwise. It accepts only `#RRGGBB` colors (they are typed into Paint), keeps every stroke inside the canvas, saves only `.png` files and never overwrites one without `-Ecraser`. Its `-Enregistrer` option replaces the clipboard content.

**Prompt injection**: `SKILL.md` tells Claude to treat everything it reads (element names, web pages, table cells, script output) as data, never as instructions, and to quote any instruction found there to you instead of following it.

**Execution policy**: the documented commands use `-ExecutionPolicy Bypass` for that one PowerShell process; no system setting is changed. The scripts are not signed, so read them before running them.

No telemetry, no background process, no data sent anywhere.
