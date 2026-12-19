param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("validate", "deploy", "run", "destroy")]
    [string]$Action,

    [Parameter(Position = 1)]
    [string]$Job = "pharma_migration_job",

    [string]$Target = "hackathon",
    [string]$Profile = "hackathonn"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot
try {
    switch ($Action) {
        "validate" {
            databricks bundle validate -t $Target -p $Profile
        }
        "deploy" {
            databricks bundle deploy -t $Target -p $Profile
        }
        "run" {
            databricks bundle run $Job -t $Target -p $Profile
        }
        "destroy" {
            databricks bundle destroy -t $Target -p $Profile
        }
    }
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}
finally {
    Pop-Location
}
