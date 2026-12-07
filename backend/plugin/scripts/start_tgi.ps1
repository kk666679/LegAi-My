param(
  [string]$SmallModel = "nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
  [string]$LargeModel = "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B",
  [int]$SmallPort = 8081,
  [int]$LargePort = 8082
)
$ErrorActionPreference = "Stop"
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
  Write-Error "Docker not found. Install Docker Desktop/NVIDIA Container Toolkit, or run TGI/vLLM externally and set TGI_SMALL_URL/TGI_LARGE_URL."
}
Write-Host "Example (requires GPU + Docker):"
Write-Host "docker run --gpus all -p ${SmallPort}:80 ghcr.io/huggingface/text-generation-inference:latest --model-id $SmallModel"
Write-Host "docker run --gpus all -p ${LargePort}:80 ghcr.io/huggingface/text-generation-inference:latest --model-id $LargeModel"
