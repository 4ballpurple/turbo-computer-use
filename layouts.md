# Remembered layouts

Positions of the fixed elements of apps and sites that expose few UI Automation elements.
Unless a section says otherwise, coordinates are in the computer-use screenshot frame (1456×819 for a 1920×1080 screen).
They only hold if the window is in the same place: check first with a screenshot at `scale: 0.3`.
Measured on one PC (1920×1080 at 100%, Windows 11 in French) on 2026-12-13: measure your own if yours differs.

## Paint (Windows 11), MAXIMIZED, physical screen pixels (1920×1080), used by draw.ps1

New 1152×648 canvas at 100%: top-left corner (384,242).
Bucket (302,88) · Oval (512,84) · Rectangle (534,84) · Triangle (600,84)
Shape outline (655,88) → No outline (655,134) · Solid outline (655,180)
Shape fill (655,128) → No fill (655,174) · Solid fill (655,220)
Color 1 (761,89) · Color 2 (761,127) · Edit colors (1053,108)
"Edit colors" dialog: hex field (1076,270) · OK (804,791) · Cancel (1116,791)
To convert to the computer-use screenshot frame (1456×819), divide by 1.3187.

## Paint (Windows 11), not maximized, x 151-1303, y 82-730; canvas 1152×648 px at 100%

Visible canvas: x 291-1163, y 219-701.

Tools: fill bucket (380,153) · pencil (349,153) · text (410,153)
Shapes: line (505,151) · ellipse (539,151) · rectangle (556,151) · rounded rectangle (573,151) · triangle (606,151)
Shape fill: menu (656,184) → "No fill" (600,220) · "Solid color" (594,255)
Color slots: color 1 / outline (727,155) · color 2 / fill (727,183)
Palette, row 1 (y 151): black 755 · gray 773 · dark red 791 · red 809 · orange 827 · yellow 846 · green 864 · blue 882 · indigo 900 · purple 918
Palette, row 2 (y 168): white 755 · light gray 773 · light brown 791 · pink 809 · gold 827 · pale yellow 846 · light green 864 · sky blue 882 · blue-gray 900 · lavender 918

Paint pitfalls:
- A shape you have just drawn stays selected: changing the color recolors it. Click another tool first (the bucket, for example) to commit it.
- Don't start a drag near the rotation handle of a shape that is still selected (about 20 px above its frame): that moves the shape instead of drawing.
- "Solid color" fill uses color 2: set both slots, then click color 1 again.
- Reliable method for rectangles and triangles: draw the outline, then fill the inside with the bucket.
- "Save as" dialog: the file name field already has focus → `ctrl+a`, type the full path, `Enter`. The folder must exist (create it in PowerShell first).
- Paint's Close button is not exposed to `uia.ps1`: close it with `(Get-Process mspaint).CloseMainWindow()` once the file is saved.

## Gemini (gemini.google.com), Claude in Chrome tab, Claude in Chrome screenshot frame 1568×746

New chat: input field (850,373).
After the answer and 3 scroll steps down: generated image (612,39)-(1178,605), "Edit" button at the top right of the image.
Measured on 2026-12-13; reused as is on the second run.

## Calculator (Windows 11): UI Automation ids (independent of language and position)

Use with `uia.ps1 -Process CalculatorApp -Steps "..." -Read CalculatorResults -Delay 30` (`-Launch calc` if it is closed).
Digits `num0Button` to `num9Button` · decimal separator `decimalSeparatorButton` · `plusButton` `minusButton` `multiplyButton` `divideButton` `equalButton`
`clearButton` (C) · `backSpaceButton` · `negateButton` · parentheses `openParenthesisButton` `closeParenthesisButton` (scientific mode only)
Chained calculation that works in both modes: `a + b = × c =` (the intermediate `=` avoids operator precedence in scientific mode).
Result: `-Read CalculatorResults` reads the display back ("Display is 222.588" on English Windows, « L’affichage est 222,588 » on the French test PC). 21 buttons + the reading in one call (measured: 5 buttons in 0.3 s).
