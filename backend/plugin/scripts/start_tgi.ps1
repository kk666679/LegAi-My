param(
  [string]$SmallModel = "nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
  [string]$LargeModel = "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B",
  [int]$SmallPort = 8081,
  [int]$LargePort = 8082,
  [ValidateSet("docker", "print")]
  [string]$Mode = "print"
)
$ErrorActionPreference = "Stop"

$smallCmd = @(
  "docker run -d --rm --name legai-tgi-bolt --gpus all --shm-size 1g -p ${SmallPort}:80",
  "ghcr.io/huggingface/text-generation-inference:latest",
  "--model-id $SmallModel"
) -join " "
$largeCmd = @(
  "docker run -d --rm --name legai-tgi-super --gpus all --shm-size 4g -p ${LargePort}:80",
  "ghcr.io/huggingface/text-generation-inference:latest",
  "--model-id $LargeModel"
) -join " "

if ($Mode -eq "docker") {
  $docker = Get-Command docker -ErrorAction SilentlyContinue
  if (-not $docker) {
    Write-Error "Docker not found. Install Docker Desktop/NVIDIA Container Toolkit, or run TGI/vLLM/MLX externally and set TGI_BOLT_URL/TGI_SUPER_URL."
  }
  Write-Host "Starting TGI containers (requires NVIDIA GPU support)..."
  Invoke-Expression $smallCmd
  Invoke-Expression $largeCmd
  Write-Host "Bolt:  http://localhost:$SmallPort/v1 (model: $SmallModel)"
  Write-Host "Super: http://localhost:$LargePort/v1 (model: $LargeModel)"
  exit 0
}

Write-Host "Configure .env.local (or env) with:"
Write-Host "TGI_BOLT_URL=http://localhost:$SmallPort/v1"
Write-Host "TGI_SUPER_URL=http://localhost:$LargePort/v1"
Write-Host "TGI_BOLT_MODEL=$SmallModel"
Write-Host "TGI_SUPER_MODEL=$LargeModel"
Write-Host ""
Write-Host "Start commands (requires GPU + Docker):"
Write-Host $smallCmd
Write-Host $largeCmd
Write-Host ""
Write-Host "MLX local dev (Super only, Apple Silicon):"
Write-Host "mlx_lm.server --model mlx-community/NVIDIA-Nemotron-3-Super-120B-A12B-6bit --port $LargePort"
Write-Host "Then set TGI_SUPER_URL=http://localhost:$LargePort/v1"
