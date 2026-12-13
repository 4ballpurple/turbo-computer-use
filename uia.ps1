<#
  uia.ps1 : lit les éléments d'interface d'une fenêtre (nom, type, coordonnées du centre) sans
  capture d'écran, grâce à UI Automation de Windows, et peut les actionner par leur nom ou leur
  identifiant (AutomationId), plusieurs à la suite, puis relire un résultat, le tout en un appel.

  Exemples :
    powershell -File uia.ps1 -Process mspaint                        # lister les éléments visibles
    powershell -File uia.ps1 -Process mspaint -Filter "Enregistrer"   # filtrer par nom
    powershell -File uia.ps1 -Process CalculatorApp -Ids              # afficher aussi les AutomationId
    powershell -File uia.ps1 -Process notepad -Name "Fichier" -Invoke
    powershell -File uia.ps1 -Process notepad -Name "Zone de texte" -Value "Bonjour"
    powershell -File uia.ps1 -Process notepad -Maximize
    powershell -File uia.ps1 -Lancer calc -Process CalculatorApp -Steps "num7Button|plusButton|num5Button|equalButton" -Lire affichage -Delay 30
    powershell -File uia.ps1 -Windows                                 # lister les fenêtres ouvertes

  Garde-fous : refuse les navigateurs, terminaux et éditeurs de code (ces applis restent limitées,
  lecture seule ou clic seul, et ce script ne sert pas à contourner ces limites), la fenêtre de Claude
  (ses demandes d'autorisation sont pour l'utilisateur), les gestionnaires de mots de passe et les
  fenêtres d'identification. -Value refuse les champs mot de passe. -Lancer n'ouvre que des applis.
#>
param(
  [string]$Process,
  [string]$Title,
  [string]$Filter,
  [string]$Name,
  [switch]$Invoke,
  [string]$Value,
  [switch]$Maximize,
  [switch]$Windows,
  [switch]$All,
  [switch]$Ids,
  [string[]]$Steps,
  [string]$Lancer,
  [string]$Lire,
  [int]$Attente = 10,
  [int]$Delay = 400,
  [int]$Max = 200
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class W {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
}
'@
[void][W]::SetProcessDPIAware()

$blocked = 'chrome','msedge','firefox','brave','opera','opera_gx','vivaldi','arc','iexplore',
           'windowsterminal','wt','powershell','pwsh','cmd','conhost','bash','mintty','wezterm-gui','alacritty',
           'code','code - insiders','cursor','windsurf','devenv','idea64','pycharm64','webstorm64','rider64','sublime_text','notepad++',
           'claude',
           '1password','bitwarden','keepass','keepassxc','dashlane','lastpass','enpass','nordpass','proton pass','roboform',
           'credentialuibroker','consent','logonui','sechealthui'
$refus = "fait partie des applis protégées (navigateur, terminal, éditeur de code, Claude, mots de passe, identification) : ce script ne les pilote pas."

$A = [System.Windows.Automation.AutomationElement]
$T = [System.Windows.Automation.TreeScope]
$TRUE_ = [System.Windows.Automation.Condition]::TrueCondition

if ($Windows) {
  Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle } |
    Sort-Object ProcessName |
    ForEach-Object { '{0,-22} {1}' -f $_.ProcessName, $_.MainWindowTitle }
  return
}

if ($Process -and ($blocked -contains $Process.ToLower())) {
  Write-Output "REFUS: '$Process' $refus"; exit 2
}

# Renvoie @(processus propriétaire de la fenêtre, handle) ou $null.
function Find-Window {
  $procs = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 }
  if ($Process) { $procs = $procs | Where-Object { $_.ProcessName -like $Process } }
  if ($Title)   { $procs = $procs | Where-Object { $_.MainWindowTitle -like "*$Title*" } }
  $p = $procs | Select-Object -First 1
  if ($p) { return ,@($p, $p.MainWindowHandle) }
  # Applis du Store (Calculatrice, Photos…) : la fenêtre appartient à ApplicationFrameHost,
  # le processus de l'appli n'a qu'une fenêtre enfant. On cherche la fenêtre qui la contient.
  if ($Process) {
    $pids = @(Get-Process -Name $Process -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
    if ($pids.Count) {
      foreach ($w in $A::RootElement.FindAll($T::Children, $TRUE_)) {
        foreach ($i in $pids) {
          try {
            $cond = [System.Windows.Automation.PropertyCondition]::new($A::ProcessIdProperty, [int]$i)
            if ($w.Current.ProcessId -eq $i -or $w.FindFirst($T::Children, $cond)) {
              return ,@((Get-Process -Id $w.Current.ProcessId), [IntPtr]$w.Current.NativeWindowHandle)
            }
          } catch { }
        }
      }
    }
  }
  return $null
}

if ($Lancer) {
  # -Lancer n'ouvre qu'une appli : son nom (calc, notepad, mspaint…), le chemin complet d'un .exe local,
  # ou une page de réglages ms-settings:. Tout le reste est refusé : adresses web, protocoles
  # (search-ms:, ms-msdt:…), documents, scripts, raccourcis, chemins réseau. Un document s'ouvre par le shell.
  try {
    $extL = [IO.Path]::GetExtension($Lancer).ToLower()
    $nomL = [IO.Path]::GetFileNameWithoutExtension($Lancer).ToLower()
  } catch { $extL = '?'; $nomL = '' }
  $estReglage = $Lancer -match '^ms-settings:[a-z0-9\-]*$'
  $estAppli = ($extL -eq '' -or $extL -eq '.exe') -and (
                $Lancer -match '^\w[\w .+\-]*$' -or
                ($Lancer -match '^[a-z]:\\' -and (Test-Path -LiteralPath $Lancer -PathType Leaf)))
  if (-not ($estReglage -or $estAppli)) {
    Write-Output "REFUS: -Lancer n'ouvre qu'une appli (nom ou chemin d'un .exe) ou une page ms-settings: ('$Lancer' refusé)."; exit 2
  }
  if ($blocked -contains $nomL) { Write-Output "REFUS: '$Lancer' $refus"; exit 2 }
  Start-Process $Lancer
}
$fin = (Get-Date).AddSeconds($(if ($Lancer) { $Attente } else { 0 }))
do { $res = Find-Window; if (-not $res) { Start-Sleep -Milliseconds 250 } } while (-not $res -and (Get-Date) -lt $fin)
if (-not $res) { Write-Output "ERREUR: aucune fenêtre trouvée (Process='$Process' Title='$Title'). Utiliser -Windows pour lister."; exit 1 }
$p = $res[0]; $hwnd = $res[1]
if ($blocked -contains $p.ProcessName.ToLower()) {
  Write-Output "REFUS: '$($p.ProcessName)' $refus"; exit 2
}

if ($Maximize) { [void][W]::ShowWindow($hwnd, 3) ; Start-Sleep -Milliseconds 300 }

$root = $A::FromHandle($hwnd)
if ($root.Current.BoundingRectangle.IsEmpty) { Write-Output "ATTENTION: fenêtre réduite ou suspendue ; relancer avec -Maximize ou la ramener au premier plan." }
Write-Output ("FENÊTRE: {0} | {1} | rect={2}" -f $p.ProcessName, $root.Current.Name, $root.Current.BoundingRectangle)

function Get-Center($e) {
  $r = $e.Current.BoundingRectangle
  if ($r.IsEmpty -or $r.Width -le 0) { return $null }
  return '{0},{1}' -f [int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)
}

$interactive = 'Button','MenuItem','Edit','ComboBox','CheckBox','RadioButton','TabItem','ListItem',
               'Hyperlink','TreeItem','SplitButton','Slider','Spinner','Document','DataItem','HeaderItem'

# Cherche d'abord un nom ou un AutomationId exact (recherche rapide côté UI Automation),
# puis un morceau de nom. Ignore les éléments hors écran.
function Find-Target($nm) {
  $c = [System.Windows.Automation.OrCondition]::new([System.Windows.Automation.Condition[]]@(
         [System.Windows.Automation.PropertyCondition]::new($A::NameProperty, $nm),
         [System.Windows.Automation.PropertyCondition]::new($A::AutomationIdProperty, $nm)))
  $e = $root.FindFirst($T::Descendants, $c)
  if ($e -and -not $e.Current.IsOffscreen) { return $e }
  $all = $root.FindAll($T::Descendants, $TRUE_)
  foreach ($e in $all) { $k = $e.Current; if (-not $k.IsOffscreen -and ($k.Name -eq $nm -or $k.AutomationId -eq $nm)) { return $e } }
  foreach ($e in $all) { if (-not $e.Current.IsOffscreen -and $e.Current.Name -like "*$nm*") { return $e } }
  return $null
}

function Invoke-Target($target) {
  $pat = $null
  if     ($target.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$pat))         { $pat.Invoke();  return 'invoqué' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pat))  { $pat.Select();  return 'sélectionné' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$pat))         { $pat.Toggle();  return 'basculé' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pat)) { $pat.Expand();  return 'déplié' }
  return $null
}

# -Steps "Fichier|Enregistrer sous" ou "num7Button|plusButton" : actionne chaque élément dans l'ordre
# (l'interface est relue à chaque étape, jusqu'à 3 s d'attente si l'élément n'est pas encore là).
if ($Steps) {
  $Steps = @($Steps | ForEach-Object { $_ -split '\|' } | Where-Object { $_ })
  $t0 = Get-Date; $i = 0
  foreach ($st in $Steps) {
    $i++
    $tg = $null; $lim = (Get-Date).AddSeconds(3)
    while (-not $tg) {
      $tg = Find-Target $st
      if (-not $tg) { if ((Get-Date) -gt $lim) { break }; Start-Sleep -Milliseconds 150 }
    }
    if (-not $tg) { Write-Output "ERREUR étape ${i}: '$st' introuvable. Arrêt ici (lister avec -Ids)."; exit 1 }
    $k = $tg.Current
    if ($k.Name -ne $st -and $k.AutomationId -ne $st) { Write-Output ("  étape {0}: '{1}' → '{2}'" -f $i, $st, $k.Name) }
    $r = Invoke-Target $tg
    if (-not $r) { Write-Output ("ERREUR étape {0}: '{1}' ne se déclenche pas par script ; cliquer à {2}. Arrêt ici." -f $i, $st, (Get-Center $tg)); exit 1 }
    if ($Delay -gt 0) { Start-Sleep -Milliseconds $Delay }
  }
  Write-Output ("OK: {0} étapes en {1:N1} s" -f $Steps.Count, ((Get-Date) - $t0).TotalSeconds)
  if (-not $Lire) { return }
}

# -Lire "affichage" : relit les textes dont le nom ou l'identifiant contient ce mot (résultat, état).
if ($Lire) {
  Start-Sleep -Milliseconds 150
  $n = 0
  foreach ($e in $root.FindAll($T::Descendants, $TRUE_)) {
    $k = $e.Current
    if ($k.IsOffscreen) { continue }
    if ($k.Name -like "*$Lire*" -or $k.AutomationId -like "*$Lire*") { Write-Output "LU: $($k.Name)"; $n++ }
    if ($n -ge 10) { break }
  }
  if (-not $n) { Write-Output "LU: rien ne correspond à '$Lire'." }
  return
}

if ($Name) {
  $target = Find-Target $Name
  if (-not $target) { Write-Output "ERREUR: élément '$Name' introuvable ou hors écran."; exit 1 }
  $type = $target.Current.ControlType.ProgrammaticName -replace '^ControlType\.',''
  Write-Output ("CIBLE: [{0}] '{1}' @ {2}" -f $type, $target.Current.Name, (Get-Center $target))

  if ($PSBoundParameters.ContainsKey('Value')) {
    if ($target.Current.IsPassword) { Write-Output "REFUS: champ mot de passe, à remplir par l'utilisateur."; exit 2 }
    $vp = $null
    if ($target.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$vp)) {
      $vp.SetValue($Value); Write-Output "OK: valeur définie."
    } else { Write-Output "ERREUR: cet élément n'accepte pas de valeur ; cliquer puis taper." ; exit 1 }
  }
  if ($Invoke) {
    $r = Invoke-Target $target
    if ($r) { Write-Output "OK: $r." } else { Write-Output "ERREUR: aucune action possible par script ; cliquer aux coordonnées ci-dessus." ; exit 1 }
  }
  return
}

$els = $root.FindAll($T::Descendants, $TRUE_)

$n = 0
foreach ($e in $els) {
  if ($n -ge $Max) { Write-Output "... (limite $Max atteinte, affiner avec -Filter)"; break }
  $c = $e.Current
  if ($c.IsOffscreen) { continue }
  $type = $c.ControlType.ProgrammaticName -replace '^ControlType\.',''
  if (-not $All -and ($interactive -notcontains $type)) { continue }
  if ($Filter -and ($c.Name -notlike "*$Filter*") -and ($c.AutomationId -notlike "*$Filter*")) { continue }
  $center = Get-Center $e
  if (-not $center) { continue }
  $label = if ($c.Name) { $c.Name } else { "(id:$($c.AutomationId))" }
  if ($label.Length -gt 60) { $label = $label.Substring(0, 57) + '...' }
  if ($Ids -and $c.Name -and $c.AutomationId) { $label = "$label [id:$($c.AutomationId)]" }
  Write-Output ('{0,-14} {1,-60} @ {2}' -f $type, $label, $center)
  $n++
}
Write-Output "TOTAL: $n éléments"
