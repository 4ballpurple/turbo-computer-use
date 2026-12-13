<#
  dessine.ps1 : dessine dans Paint (plein écran, 1920×1080 à 100 %, canevas neuf 1152×648) les formes
  d'un fichier produit par analyse_image.py, à vitesse native, avec la souris et le clavier.

    powershell -NoProfile -ExecutionPolicy Bypass -File dessine.ps1 -Spec spec.json [-Maximiser] [-Enregistrer C:\chemin\dessin.png] [-Pause 30]

  -Maximiser   : maximise Paint par ShowWindow (ne pas utiliser win+up : si Paint est déjà maximisé ou à moitié
                 ancré, win+up l'ancre en moitié haute avec l'assistant d'ancrage, et le dessin tombe à côté).
  -Enregistrer : après le dessin, Ctrl+A / Ctrl+C dans Paint puis écrit le PNG depuis le presse-papiers
                 (pas de boîte « Enregistrer sous », dont le type par défaut est « .paint »). Remplace le presse-papiers.

  Sécurité : avant chaque groupe d'actions, vérifie que Paint est au premier plan, sinon s'arrête net.
  Les positions viennent de UI Automation (relevées le 13/12/2026, Paint plein écran) ; voir dispositions.md.
#>
param([Parameter(Mandatory)][string]$Spec, [int]$Pause = 8, [int]$Ouverture = 300, [switch]$Maximiser, [string]$Enregistrer, [switch]$Ecraser)

# -Enregistrer : un .png seulement, et jamais par-dessus un fichier existant sans -Ecraser.
if ($Enregistrer) {
  if ([IO.Path]::GetExtension($Enregistrer).ToLower() -ne '.png') { Write-Output 'ERREUR: -Enregistrer attend un chemin en .png.'; exit 1 }
  if ((Test-Path -LiteralPath $Enregistrer) -and -not $Ecraser) { Write-Output "ERREUR: '$Enregistrer' existe déjà (ajouter -Ecraser pour le remplacer)."; exit 1 }
}

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Path (Join-Path $PSScriptRoot 'souris.cs')
[void][S]::SetProcessDPIAware()

# --- Positions (pixels écran physiques, Paint plein écran) ---
$P = @{
  Seau = 302,88; Rect = 534,84; Ovale = 512,84; Triangle = 600,84
  Contour = 655,88; AucunContour = 655,134; RemplForme = 655,128; RemplUni = 655,220
  Couleur1 = 761,89; Couleur2 = 761,127; ModifCouleurs = 1053,108
  Hex = 1076,270; OK = 804,791
}
$Cx = 384; $Cy = 242   # coin haut-gauche du canevas

$paint = Get-Process mspaint -ErrorAction SilentlyContinue | Where-Object MainWindowHandle -ne 0 | Select-Object -First 1
if (-not $paint) { Write-Output 'ERREUR: Paint n''est pas ouvert.'; exit 1 }
if ($Maximiser) { [void][S]::ShowWindow($paint.MainWindowHandle, 3); Start-Sleep -Milliseconds 600 }
# Paint doit déjà être au premier plan (open_application juste avant) ; -Maximiser le met en plein écran (pas win+up).
function Test-Point($x, $y) {
  if (-not [S]::Owns($paint.Id, $x, $y)) { Write-Output "ARRÊT: une autre fenêtre que Paint est en ($x,$y). Ramener Paint devant puis relancer."; exit 3 }
}
function Test-Paint { Test-Point $Cx ($Cy + 300); Test-Point 302 88 }
function Clic($k) { Test-Point $P[$k][0] $P[$k][1]; [S]::Click($P[$k][0], $P[$k][1], $Pause) }
function Set-Couleur($hex) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $e = [S]::Color($paint.Id, $hex, $P.ModifCouleurs[0], $P.ModifCouleurs[1], $P.Hex[0], $P.Hex[1], $P.OK[0], $P.OK[1], $Ouverture)
  if ($e) { Write-Output $e; exit 3 }
  $script:tCouleurs += $sw.Elapsed.TotalSeconds
}

$d = Get-Content $Spec -Raw -Encoding UTF8 | ConvertFrom-Json
# Couleurs : #RRGGBB seulement, car elles sont tapées au clavier dans Paint.
foreach ($c in @($d.fond) + @($d.formes | ForEach-Object { $_.couleur })) {
  if ("$c" -notmatch '^#?[0-9A-Fa-f]{6}$') { Write-Output "ERREUR: couleur '$c' invalide (attendu #RRGGBB)."; exit 1 }
}
# Chaque point est ramené dans le canevas neuf (1152×648) : aucun tracé ne sort de Paint.
function Borne($v, $max) { [Math]::Max(0, [Math]::Min($max - 1, [int]$v)) }
$t0 = Get-Date
$script:tCouleurs = 0; $tTraces = 0
Test-Paint

# Fond : couleur 1 + seau
Clic Couleur1; Set-Couleur $d.fond
Clic Seau; Test-Point ($Cx + 40) ($Cy + 40); [S]::Click($Cx + 40, $Cy + 40, $Pause)

# Formes : sans contour, remplissage uni.
# Règle de Paint : le contour prend la couleur de l'emplacement ACTIF, le remplissage prend l'AUTRE.
# Donc : régler la couleur 2, puis réactiver la couleur 1 avant de tracer.
Clic Rect; Clic Contour; Start-Sleep -Milliseconds 350; Clic AucunContour; Start-Sleep -Milliseconds 150
Clic RemplForme; Start-Sleep -Milliseconds 350; Clic RemplUni; Start-Sleep -Milliseconds 150
$courante = ''; $outil = ''
$n = 0
foreach ($f in $d.formes) {
  Test-Paint
  if ($f.couleur -ne $courante) { Clic Seau; Clic Couleur2; Set-Couleur $f.couleur; Clic Couleur1; $courante = $f.couleur }
  # (pas de « $liste = if ... » : PowerShell déplierait la boîte en 4 nombres)
  if ($f.type -eq 'bandes') { $liste = $f.bandes } elseif ($f.type -eq 'ovales') { $liste = $f.boites } else { $liste = @(,$f.boite) }
  $plat = New-Object System.Collections.Generic.List[int]
  foreach ($bx in $liste) { $plat.Add($Cx + (Borne $bx[0] 1152)); $plat.Add($Cy + (Borne $bx[1] 648)); $plat.Add($Cx + (Borne $bx[2] 1152)); $plat.Add($Cy + (Borne $bx[3] 648)) }
  $o = switch ($f.type) { 'ovale' { 'Ovale' } 'ovales' { 'Ovale' } 'triangle' { 'Triangle' } default { 'Rect' } }
  $sw2 = [Diagnostics.Stopwatch]::StartNew()
  $err = [S]::Shapes($paint.Id, $plat.ToArray(), $P.Seau[0], $P.Seau[1], $P[$o][0], $P[$o][1], $Pause)
  $tTraces += $sw2.Elapsed.TotalSeconds
  if ($err) { Write-Output $err; exit 3 }
  $n += $plat.Count / 4
}
Clic Seau
if ($Enregistrer) {
  $fp = 0; [void][S]::GetWindowThreadProcessId([S]::GetForegroundWindow(), [ref]$fp)
  if ($fp -ne $paint.Id) { Write-Output 'ARRÊT: Paint n''est pas la fenêtre active, enregistrement annulé.'; exit 3 }
  [Windows.Forms.Clipboard]::Clear()
  [S]::Ctrl(0x41); Start-Sleep -Milliseconds 300; [S]::Ctrl(0x43); Start-Sleep -Milliseconds 500; [S]::Key(0x1B)
  $img = $null
  for ($k = 0; $k -lt 10 -and -not $img; $k++) { Start-Sleep -Milliseconds 200; $img = [Windows.Forms.Clipboard]::GetImage() }
  if (-not $img) { Write-Output 'ERREUR: pas d''image dans le presse-papiers après Ctrl+C.'; exit 4 }
  $img.Save($Enregistrer, [Drawing.Imaging.ImageFormat]::Png)
  Write-Output ("Enregistré : {0} ({1}×{2})" -f $Enregistrer, $img.Width, $img.Height)
}
Write-Output ("OK: {0} tracés en {1:N1} s (couleurs {2:N1} s, tracés {3:N1} s)" -f $n, ((Get-Date) - $t0).TotalSeconds, $script:tCouleurs, $tTraces)
