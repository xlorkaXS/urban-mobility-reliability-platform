param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$PipelineArgs
)

$ErrorActionPreference = "Stop"

& python (Join-Path $PSScriptRoot "scripts\run_pipeline.py") @PipelineArgs
