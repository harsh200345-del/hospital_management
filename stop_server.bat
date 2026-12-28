@echo off
echo Stopping ASTHA Flask server on port 5000...
powershell -NoProfile -Command "$conns = Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue; if ($conns) { $conns | Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue; Write-Host ('Stopped PID ' + $_) } } else { Write-Host 'No server running on port 5000.' }"
pause
