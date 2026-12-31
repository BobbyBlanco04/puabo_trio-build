#Requires -RunAsAdministrator
# Maps the k3s ingress hosts to 127.0.0.1 and forwards 80/443 to the WSL IP.
$ErrorActionPreference = "Stop"

$wslIp = (wsl.exe -e hostname -I).Trim().Split()[0]
if (-not $wslIp) { throw "Could not read WSL IP" }
Write-Host "WSL IP: $wslIp"

$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"
$names = @(
  "dashboard.puabo.trio",
  "activate.system.puabo.trio",
  "puabo.trio",
  "puabo.trio.3vo",
  "3vo.online",
  "www.3vo.online"
)
$lines = Get-Content $hosts | Where-Object {
  $p = $_ -split '\s+'
  $p.Count -lt 2 -or ($names -notcontains $p[1])
}
Set-Content -Path $hosts -Value $lines -Encoding ASCII
foreach ($n in $names) { Add-Content -Path $hosts -Value "127.0.0.1 $n" -Encoding ASCII }
Write-Host "hosts updated for: $($names -join ', ')"

Start-Service iphlpsvc -ErrorAction SilentlyContinue
netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=80  | Out-Null
netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=443 | Out-Null
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=80 connectaddress=$wslIp connectport=80  | Out-Null
netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=443 connectaddress=$wslIp connectport=443 | Out-Null
Write-Host "portproxy:"
netsh interface portproxy show all

ipconfig /flushdns | Out-Null
Write-Host "tests:"
curl.exe -s -o NUL -w "dashboard.puabo.trio  HTTP %{http_code}`n" -H "Host: dashboard.puabo.trio" http://127.0.0.1/
curl.exe -s -o NUL -w "activate.system      HTTP %{http_code}`n" -H "Host: activate.system.puabo.trio" http://127.0.0.1/
curl.exe -s -o NUL -w "3vo.online health    HTTP %{http_code}`n" -H "Host: 3vo.online" http://127.0.0.1/fabric/health
curl.exe -sk -o NUL -w "3vo.online HTTPS     HTTP %{http_code}`n" -H "Host: 3vo.online" https://127.0.0.1/fabric/health
curl.exe -s -o NUL -w "puabo.trio.3vo health HTTP %{http_code}`n" -H "Host: puabo.trio.3vo" http://127.0.0.1/fabric/health
Write-Host "done. Re-run after every WSL restart (WSL IP can change)."
