# Execute le workflow tp5-fraude avec le mode batch de KNIME 5.8 et affiche la fin du journal.
param([string]$wf = 'C:\mlops\tp-mlops\workflows\tp5-fraude', [string]$knime = (Get-ChildItem C:\mlops\knime58\*\knime.exe | Select-Object -First 1).FullName)
$log = 'C:\mlops\knime-batch-ws\.metadata\knime\knime.log'
if (Test-Path $log) { Remove-Item $log -Force }
$a = '-nosplash','-consoleLog','-reset','-nosave','-application','org.knime.product.KNIME_BATCH_APPLICATION',"-workflowDir=$wf",'-data','C:\mlops\knime-batch-ws','--launcher.suppressErrors'
$p = Start-Process $knime -ArgumentList $a -PassThru -WindowStyle Hidden -RedirectStandardOutput C:\mlops\logs\knime.out -RedirectStandardError C:\mlops\logs\knime.err
$null = $p.WaitForExit(1500000)
if (-not $p.HasExited) { 'delai depasse'; Stop-Process -Id $p.Id -Force }
"code de sortie : $($p.ExitCode)"
Get-Content C:\mlops\logs\knime.err, C:\mlops\logs\knime.out | Where-Object { $_ -notmatch '^(--add|-D|-X|CompileCommand|-server|-os|-ws|-arch|-launcher|-name|-startup|-vm|--launcher)' } | Select-Object -Last 20 | ForEach-Object { $_.Substring(0, [Math]::Min(230, $_.Length)) }
if (Test-Path $log) { Select-String -Path $log -Pattern ' ERROR | WARN ' | Select-Object -Last 25 | ForEach-Object { $_.Line -replace '^.*? : (ERROR|WARN) *: [^:]*:[^:]*: ', '$1 ' } | ForEach-Object { $_.Substring(0, [Math]::Min(230, $_.Length)) } }
Get-ChildItem C:\mlops\tp-mlops\reports\knime -ErrorAction SilentlyContinue | Select-Object Name, Length
