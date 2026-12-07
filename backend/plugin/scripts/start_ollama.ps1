param(
  [string]$Model = "bge-m3",
  [string]$Bind = "127.0.0.1:11434"
)
$ErrorActionPreference = "Stop"
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
  Write-Error "ollama CLI not found. Install Ollama first: https://ollama.com/download"
}
$env:OLLAMA_HOST = "http://$Bind"
Write-Host "Starting Ollama at $env:OLLAMA_HOST"
Start-Process -FilePath $ollama.Source -ArgumentList "serve" -WindowStyle Hidden
Start-Sleep -Seconds 2
& $ollama.Source pull $Model
Invoke-WebRequest -Uri "http://$Bind/api/tags" -UseBasicParsing | Out-Null
Write-Host "Ollama ready; model $Model pulled."
