<#
  uia.ps1: reads the UI elements of a window (type, name, center coordinates) without a screenshot,
  through Windows UI Automation, and can act on them by name or AutomationId, several in a row,
  then read back a result, all in one call.

  Examples (names follow the Windows display language; AutomationIds don't):
    powershell -File uia.ps1 -Windows                                  # list the open windows
    powershell -File uia.ps1 -Process mspaint                          # list the visible elements
    powershell -File uia.ps1 -Process mspaint -Filter "Save"           # filter by name or AutomationId
    powershell -File uia.ps1 -Process CalculatorApp -Ids               # also show the AutomationIds
    powershell -File uia.ps1 -Process notepad -Name "File" -Invoke
    powershell -File uia.ps1 -Process notepad -Maximize
    powershell -File uia.ps1 -Launch calc -Process CalculatorApp -Steps "num7Button|plusButton|num5Button|equalButton" -Read CalculatorResults -Delay 30

  Safeguards: refuses browsers, terminals and code editors (computer use keeps these apps read-only
  or click-only, and this script is not a way around that), Claude's own window (its permission
  prompts are for the user), password managers and sign-in windows. -Value refuses password fields.
  -Launch only opens apps.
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
  [string]$Launch,
  [string]$Read,
  [int]$Timeout = 10,
  [int]$Delay = 400,
  [int]$Max = 200
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$inv = [Globalization.CultureInfo]::InvariantCulture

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
$refused = "is a protected app (browser, terminal, code editor, Claude, password manager, sign-in window): this script does not drive it."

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
  Write-Output "REFUSED: '$Process' $refused"; exit 2
}

# Returns @(process that owns the window, window handle) or $null.
function Find-Window {
  $procs = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 }
  if ($Process) { $procs = $procs | Where-Object { $_.ProcessName -like $Process } }
  if ($Title)   { $procs = $procs | Where-Object { $_.MainWindowTitle -like "*$Title*" } }
  $p = $procs | Select-Object -First 1
  if ($p) { return ,@($p, $p.MainWindowHandle) }
  # Store apps (Calculator, Photos...): the window belongs to ApplicationFrameHost and the app's own
  # process only has a child window. Look for the top-level window that contains it.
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

if ($Launch) {
  # -Launch only opens an app: its name (calc, notepad, mspaint...), the full path of a local .exe,
  # or an ms-settings: page. Everything else is refused: web addresses, protocols (search-ms:,
  # ms-msdt:...), documents, scripts, shortcuts, network paths. Open a document from the shell instead.
  try {
    $ext = [IO.Path]::GetExtension($Launch).ToLower()
    $base = [IO.Path]::GetFileNameWithoutExtension($Launch).ToLower()
  } catch { $ext = '?'; $base = '' }
  $isSetting = $Launch -match '^ms-settings:[a-z0-9\-]*$'
  $isApp = ($ext -eq '' -or $ext -eq '.exe') -and (
             $Launch -match '^\w[\w .+\-]*$' -or
             ($Launch -match '^[a-z]:\\' -and (Test-Path -LiteralPath $Launch -PathType Leaf)))
  if (-not ($isSetting -or $isApp)) {
    Write-Output "REFUSED: -Launch only opens an app (a name or the path of an .exe) or an ms-settings: page ('$Launch' refused)."; exit 2
  }
  if ($blocked -contains $base) { Write-Output "REFUSED: '$Launch' $refused"; exit 2 }
  Start-Process $Launch
}
$end = (Get-Date).AddSeconds($(if ($Launch) { $Timeout } else { 0 }))
do { $res = Find-Window; if (-not $res) { Start-Sleep -Milliseconds 250 } } while (-not $res -and (Get-Date) -lt $end)
if (-not $res) { Write-Output "ERROR: no window found (Process='$Process' Title='$Title'). Use -Windows to list them."; exit 1 }
$p = $res[0]; $hwnd = $res[1]
if ($blocked -contains $p.ProcessName.ToLower()) {
  Write-Output "REFUSED: '$($p.ProcessName)' $refused"; exit 2
}

if ($Maximize) { [void][W]::ShowWindow($hwnd, 3); Start-Sleep -Milliseconds 300 }

$root = $A::FromHandle($hwnd)
$rc = $root.Current.BoundingRectangle
if ($rc.IsEmpty) {
  $rect = 'none'
  Write-Output "WARNING: window minimized or suspended; run again with -Maximize or bring it to the front."
} else {
  $rect = '{0},{1},{2},{3}' -f [int]$rc.X, [int]$rc.Y, [int]$rc.Width, [int]$rc.Height
}
Write-Output ("WINDOW: {0} | {1} | rect={2}" -f $p.ProcessName, $root.Current.Name, $rect)

function Get-Center($e) {
  $r = $e.Current.BoundingRectangle
  if ($r.IsEmpty -or $r.Width -le 0) { return $null }
  return '{0},{1}' -f [int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2)
}

$interactive = 'Button','MenuItem','Edit','ComboBox','CheckBox','RadioButton','TabItem','ListItem',
               'Hyperlink','TreeItem','SplitButton','Slider','Spinner','Document','DataItem','HeaderItem'

# Looks for an exact name or AutomationId first (fast search on the UI Automation side),
# then for part of a name. Skips off-screen elements.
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
  if     ($target.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$pat))         { $pat.Invoke();  return 'invoked' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pat))  { $pat.Select();  return 'selected' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$pat))         { $pat.Toggle();  return 'toggled' }
  elseif ($target.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$pat)) { $pat.Expand();  return 'expanded' }
  return $null
}

# -Steps "File|Save as" or "num7Button|plusButton": acts on each element in order
# (the interface is read again at each step, waiting up to 3 s for an element that isn't there yet).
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
    if (-not $tg) { Write-Output "ERROR at step ${i}: '$st' not found. Stopping here (list the elements with -Ids)."; exit 1 }
    $k = $tg.Current
    if ($k.Name -ne $st -and $k.AutomationId -ne $st) { Write-Output ("  step {0}: '{1}' -> '{2}'" -f $i, $st, $k.Name) }
    $r = Invoke-Target $tg
    if (-not $r) { Write-Output ("ERROR at step {0}: '{1}' can't be triggered by script; click at {2}. Stopping here." -f $i, $st, (Get-Center $tg)); exit 1 }
    if ($Delay -gt 0) { Start-Sleep -Milliseconds $Delay }
  }
  Write-Output ([string]::Format($inv, 'OK: {0} steps in {1:N1} s', $Steps.Count, ((Get-Date) - $t0).TotalSeconds))
  if (-not $Read) { return }
}

# -Read "CalculatorResults": reads back the elements whose name or AutomationId contains this text (a result, a state).
if ($Read) {
  Start-Sleep -Milliseconds 150
  $n = 0
  foreach ($e in $root.FindAll($T::Descendants, $TRUE_)) {
    $k = $e.Current
    if ($k.IsOffscreen) { continue }
    if ($k.Name -like "*$Read*" -or $k.AutomationId -like "*$Read*") { Write-Output "READ: $($k.Name)"; $n++ }
    if ($n -ge 10) { break }
  }
  if (-not $n) { Write-Output "READ: nothing matches '$Read'." }
  return
}

if ($Name) {
  $target = Find-Target $Name
  if (-not $target) { Write-Output "ERROR: element '$Name' not found or off screen."; exit 1 }
  $type = $target.Current.ControlType.ProgrammaticName -replace '^ControlType\.',''
  Write-Output ("TARGET: [{0}] '{1}' @ {2}" -f $type, $target.Current.Name, (Get-Center $target))

  if ($PSBoundParameters.ContainsKey('Value')) {
    if ($target.Current.IsPassword) { Write-Output "REFUSED: password field, for the user to fill in."; exit 2 }
    $vp = $null
    if ($target.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern, [ref]$vp)) {
      $vp.SetValue($Value); Write-Output "OK: value set."
    } else { Write-Output "ERROR: this element doesn't take a value; click it, then type."; exit 1 }
  }
  if ($Invoke) {
    $r = Invoke-Target $target
    if ($r) { Write-Output "OK: $r." } else { Write-Output "ERROR: no action possible by script; click at the coordinates above."; exit 1 }
  }
  return
}

$els = $root.FindAll($T::Descendants, $TRUE_)

$n = 0
foreach ($e in $els) {
  if ($n -ge $Max) { Write-Output "... (limit of $Max reached, narrow it down with -Filter)"; break }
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
Write-Output "TOTAL: $n elements"
