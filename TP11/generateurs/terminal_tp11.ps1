# Ouvre une vraie fenetre PowerShell (conhost) qui reste ouverte et lance une commande longue
# (API, site, serveur muet...). Le titre sert ensuite a la capturer avec fenetre.py.
# usage : terminal_tp11.ps1 -titre "TP11 terminal 1 - API" -dossier C:\...\api -commande "uvicorn ..." [-cols 120 -rows 30]
param([string]$titre, [string]$dossier, [string]$commande, [int]$cols = 120, [int]$rows = 30, [string]$venv = 'C:\mlops\tp-mlops\.venv')
$lab = Split-Path $venv -Leaf
$tag = [guid]::NewGuid().ToString('N').Substring(0, 6)
$f = "C:\mlops\logs\term_$tag.ps1"
$esc = $commande.Replace("'", "''")
@"
`$host.UI.RawUI.WindowTitle = '$titre'
`$r = `$host.UI.RawUI
`$r.BufferSize = New-Object Management.Automation.Host.Size($cols, 3000)
`$r.WindowSize = New-Object Management.Automation.Host.Size($cols, $rows)
`$OutputEncoding = [Console]::OutputEncoding = [Text.Encoding]::UTF8
`$env:PYTHONIOENCODING = 'utf-8'
Set-Location '$dossier'
. $venv\Scripts\Activate.ps1
Clear-Host
Write-Host -NoNewline '($lab) PS '; Write-Host -NoNewline (Get-Location).Path; Write-Host -NoNewline '> '; Write-Host -ForegroundColor Yellow '$esc'
Invoke-Expression '$esc'
"@ | Set-Content -Encoding utf8 $f
$p = Start-Process conhost.exe -PassThru -ArgumentList "powershell.exe -NoExit -NoProfile -ExecutionPolicy Bypass -File $f"
"$titre : conhost PID $($p.Id)"


