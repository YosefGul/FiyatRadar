$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python Scripts/configure.py
python Scripts/assets.py
docker compose up --build -d --wait
if ($LASTEXITCODE -ne 0) { throw "Docker Compose" }
$webPort = ((Get-Content .env | Where-Object { $_ -match '^WEB_PORT=' }) -split '=')[1]
Start-Sleep -Seconds 3
Start-Process "http://127.0.0.1:$webPort"
