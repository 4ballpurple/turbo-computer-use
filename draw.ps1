<#
  draw.ps1: draws in Paint (maximized, 1920x1080 at 100%, new 1152x648 canvas) the shapes of a spec
  file made by analyze_image.py, at native speed, with the mouse and the keyboard.

    powershell -NoProfile -ExecutionPolicy Bypass -File draw.ps1 -Spec spec.json [-Maximize] [-Save C:\path\drawing.png] [-Overwrite] [-Pause 8] [-DryRun]

  -Maximize : maximizes Paint with ShowWindow (don't use win+up: if Paint is already maximized or snapped,
              win+up snaps it to the top half and opens Snap Assist, and the drawing lands outside Paint).
  -Save     : after drawing, Ctrl+A / Ctrl+C in Paint, then writes the PNG from the clipboard (no "Save as"
              dialog, whose default type is ".paint"). Replaces the clipboard content. A .png path only,
              and an existing file is never replaced without -Overwrite.
  -DryRun   : checks the spec and lists the strokes, without touching Paint, the mouse or the keyboard.

  Safety: before every click and drag, checks that Paint is the window under the cursor, and stops otherwise.
  Positions come from UI Automation (measured on 2026-12-13, Paint maximized at 1920x1080); see layouts.md.
#>
param([Parameter(Mandatory)][string]$Spec, [int]$Pause = 8, [int]$DialogDelay = 300,
      [switch]$Maximize, [string]$Save, [switch]$Overwrite, [switch]$DryRun)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$inv = [Globalization.CultureInfo]::InvariantCulture

# -Save: a .png only, and never over an existing file without -Overwrite.
if ($Save) {
  $Save = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Save)
  if ([IO.Path]::GetExtension($Save).ToLower() -ne '.png') { Write-Output 'ERROR: -Save expects a .png path.'; exit 1 }
  if ((Test-Path -LiteralPath $Save) -and -not $Overwrite) { Write-Output "ERROR: '$Save' already exists (add -Overwrite to replace it)."; exit 1 }
}

# --- Positions (physical screen pixels, Paint maximized) ---
$P = @{
  Bucket = 302,88; Rect = 534,84; Oval = 512,84; Triangle = 600,84
  Outline = 655,88; NoOutline = 655,134; Fill = 655,128; SolidFill = 655,220
  Color1 = 761,89; Color2 = 761,127; EditColors = 1053,108
  Hex = 1076,270; OK = 804,791
}
$Cx = 384; $Cy = 242   # top-left corner of the canvas

$d = Get-Content -LiteralPath $Spec -Raw -Encoding UTF8 | ConvertFrom-Json
if ($null -eq $d.background -or $null -eq $d.PSObject.Properties['shapes']) {
  Write-Output "ERROR: '$Spec' is not a spec made by analyze_image.py (expected 'background' and 'shapes')."; exit 1
}
# Colors: #RRGGBB only, since they are typed into Paint.
foreach ($c in @($d.background) + @($d.shapes | ForEach-Object { $_.color })) {
  if ("$c" -notmatch '^#?[0-9A-Fa-f]{6}$') { Write-Output "ERROR: invalid color '$c' (expected #RRGGBB)."; exit 1 }
}

# Every point is clamped to the new canvas (1152x648): no stroke leaves Paint.
function Limit($v, $max) { [Math]::Max(0, [Math]::Min($max - 1, [int]$v)) }
$plan = @(foreach ($f in $d.shapes) {
  # (no "$boxes = if ...": PowerShell would unroll a single box into 4 numbers)
  if ($f.type -eq 'bands') { $boxes = $f.bands } elseif ($f.type -eq 'ovals') { $boxes = $f.boxes } else { $boxes = @(,$f.box) }
  $flat = New-Object System.Collections.Generic.List[int]
  foreach ($bx in $boxes) { $flat.Add($Cx + (Limit $bx[0] 1152)); $flat.Add($Cy + (Limit $bx[1] 648)); $flat.Add($Cx + (Limit $bx[2] 1152)); $flat.Add($Cy + (Limit $bx[3] 648)) }
  $tool = switch ($f.type) { 'oval' { 'Oval' } 'ovals' { 'Oval' } 'triangle' { 'Triangle' } default { 'Rect' } }
  [pscustomobject]@{ Color = $f.color; Tool = $tool; Points = $flat.ToArray() }
})

if ($DryRun) {
  $strokes = 0; $changes = 0; $last = ''
  foreach ($s in $plan) { $strokes += $s.Points.Length / 4; if ($s.Color -ne $last) { $changes++; $last = $s.Color } }
  Write-Output ("DRY RUN: background {0}, {1} shapes, {2} strokes, {3} color changes. Paint was not touched." -f $d.background, $plan.Count, $strokes, $changes)
  foreach ($s in $plan) { Write-Output ("  {0,-8} {1}  x{2}" -f $s.Tool, $s.Color, ($s.Points.Length / 4)) }
  exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -Path (Join-Path $PSScriptRoot 'mouse.cs')
[void][S]::SetProcessDPIAware()

$paint = Get-Process mspaint -ErrorAction SilentlyContinue | Where-Object MainWindowHandle -ne 0 | Select-Object -First 1
if (-not $paint) { Write-Output 'ERROR: Paint is not open.'; exit 1 }
if ($Maximize) { [void][S]::ShowWindow($paint.MainWindowHandle, 3); Start-Sleep -Milliseconds 600 }
# Paint must already be in front (open_application right before); -Maximize makes it full screen (not win+up).
function Test-Point($x, $y) {
  if (-not [S]::Owns($paint.Id, $x, $y)) { Write-Output "STOP: a window other than Paint is at ($x,$y). Bring Paint to the front and run again."; exit 3 }
}
function Test-Paint { Test-Point $Cx ($Cy + 300); Test-Point $P.Bucket[0] $P.Bucket[1] }
function Press($k) { Test-Point $P[$k][0] $P[$k][1]; [S]::Click($P[$k][0], $P[$k][1], $Pause) }
function Set-Color($hex) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $e = [S]::Color($paint.Id, $hex, $P.EditColors[0], $P.EditColors[1], $P.Hex[0], $P.Hex[1], $P.OK[0], $P.OK[1], $DialogDelay)
  if ($e) { Write-Output $e; exit 3 }
  $script:tColors += $sw.Elapsed.TotalSeconds
}

$t0 = Get-Date
$script:tColors = 0; $tStrokes = 0
Test-Paint

# Background: color 1 + bucket
Press Color1; Set-Color $d.background
Press Bucket; Test-Point ($Cx + 40) ($Cy + 40); [S]::Click($Cx + 40, $Cy + 40, $Pause)

# Shapes: no outline, solid fill.
# Paint's rule: the outline takes the color of the ACTIVE slot, the fill takes the OTHER one.
# So: set color 2, then select color 1 again before drawing.
Press Rect; Press Outline; Start-Sleep -Milliseconds 350; Press NoOutline; Start-Sleep -Milliseconds 150
Press Fill; Start-Sleep -Milliseconds 350; Press SolidFill; Start-Sleep -Milliseconds 150
$current = ''
$n = 0
foreach ($s in $plan) {
  Test-Paint
  if ($s.Color -ne $current) { Press Bucket; Press Color2; Set-Color $s.Color; Press Color1; $current = $s.Color }
  $sw2 = [Diagnostics.Stopwatch]::StartNew()
  $err = [S]::Shapes($paint.Id, $s.Points, $P.Bucket[0], $P.Bucket[1], $P[$s.Tool][0], $P[$s.Tool][1], $Pause)
  $tStrokes += $sw2.Elapsed.TotalSeconds
  if ($err) { Write-Output $err; exit 3 }
  $n += $s.Points.Length / 4
}
Press Bucket
if ($Save) {
  $fp = 0; [void][S]::GetWindowThreadProcessId([S]::GetForegroundWindow(), [ref]$fp)
  if ($fp -ne $paint.Id) { Write-Output 'STOP: Paint is not the active window; nothing was saved.'; exit 3 }
  [Windows.Forms.Clipboard]::Clear()
  [S]::Ctrl(0x41); Start-Sleep -Milliseconds 300; [S]::Ctrl(0x43); Start-Sleep -Milliseconds 500; [S]::Key(0x1B)
  $img = $null
  for ($k = 0; $k -lt 10 -and -not $img; $k++) { Start-Sleep -Milliseconds 200; $img = [Windows.Forms.Clipboard]::GetImage() }
  if (-not $img) { Write-Output 'ERROR: no image on the clipboard after Ctrl+C.'; exit 4 }
  $img.Save($Save, [Drawing.Imaging.ImageFormat]::Png)
  Write-Output ("Saved: {0} ({1}x{2})" -f $Save, $img.Width, $img.Height)
}
Write-Output ([string]::Format($inv, 'OK: {0} strokes in {1:N1} s (colors {2:N1} s, strokes {3:N1} s)', $n, ((Get-Date) - $t0).TotalSeconds, $script:tColors, $tStrokes))
