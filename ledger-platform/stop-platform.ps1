$ErrorActionPreference = 'SilentlyContinue'

# Collect PIDs of every process belonging to this platform.
$kill = New-Object 'System.Collections.Generic.HashSet[int]'

# 1) Match by command line (works even when the console window title changed).
Get-CimInstance Win32_Process | ForEach-Object {
    $cl = $_.CommandLine
    if ($cl -and (
        $cl -match 'manage\.py\s+runserver' -or
        $cl -match 'npm(\.cmd)?\s+run\s+dev' -or
        $cl -match 'npm-cli\.js' -or
        $cl -match 'vite' -or
        $cl -match 'start-platform\.bat'
    )) {
        [void]$kill.Add([int]$_.ProcessId)
    }
}

# 2) From each port listener, walk up the parent chain and collect cmd/python/node
#    ancestors (stop at any other process so explorer / this host is never touched).
foreach ($port in @(41770, 41771)) {
    Get-NetTCPConnection -LocalPort $port -State Listen | ForEach-Object {
        $p = [int]$_.OwningProcess
        $guard = 0
        while ($p -and $guard -lt 16) {
            $guard++
            $pr = Get-CimInstance Win32_Process -Filter "ProcessId=$p"
            if (-not $pr) { break }
            $nm = $pr.Name.ToLowerInvariant()
            if ($nm -in @('cmd.exe', 'python.exe', 'pythonw.exe', 'node.exe')) {
                [void]$kill.Add($p)
                $p = [int]$pr.ParentProcessId
            } else {
                break
            }
        }
    }
}

# 3) Never kill ourselves or our ancestors (the shell running this script).
$selfChain = @()
$p = $PID
$guard = 0
while ($p -and $guard -lt 16) {
    $guard++
    $selfChain += $p
    $pr = Get-CimInstance Win32_Process -Filter "ProcessId=$p"
    if (-not $pr) { break }
    $p = [int]$pr.ParentProcessId
}

foreach ($k in $kill) {
    if ($selfChain -notcontains $k) {
        Stop-Process -Id $k -Force -ErrorAction SilentlyContinue
        Write-Host "    stopped PID=$k"
    }
}
