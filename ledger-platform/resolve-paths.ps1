$ErrorActionPreference = 'SilentlyContinue'

# Resolve python / npm without hard-coding any drive letter or install folder.
# Reads both the current PATH and the persistent PATH stored in the registry:
# a double-clicked .bat inherits Explorer's old PATH, which may predate the
# Node/Python install, while the registry always holds the up-to-date value.
$regDirs = @()
$machine = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment' -Name Path).Path
$user = (Get-ItemProperty 'HKCU:\Environment' -Name Path).Path
if ($machine) { $regDirs += ($machine -split ';') }
if ($user) { $regDirs += ($user -split ';') }

function Find-Tool([string]$name, [string[]]$extensions) {
    $dirs = @()
    $dirs += ($env:PATH -split ';')
    $dirs += $regDirs
    foreach ($dir in $dirs) {
        if (-not $dir) { continue }
        $dir = [Environment]::ExpandEnvironmentVariables($dir)
        foreach ($ext in $extensions) {
            $candidate = Join-Path -Path $dir -ChildPath ($name + $ext)
            if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
        }
    }
    return $null
}

$py = Find-Tool 'python' @('.exe', '.com', '')
$npm = Find-Tool 'npm' @('.cmd', '.bat', '.exe', '')

if ($py) { Write-Output "PYTHON=$py" }
if ($npm) { Write-Output "NPM=$npm" }
