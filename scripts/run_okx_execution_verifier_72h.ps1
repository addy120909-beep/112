$ErrorActionPreference = "Stop"

Set-Location -Path (Split-Path -Parent $PSScriptRoot)

python -B scripts\okx_execution_verifier.py `
  --symbol BTC/USDT:USDT `
  --size 1 `
  --leverage 10 `
  --duration-seconds 259200 `
  --poll-seconds 10 `
  --stop-loss-bps 35 `
  --take-profit-bps 70 `
  --close-on-finish

