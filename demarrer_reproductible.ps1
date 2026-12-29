param(
    [int]$Port = 3000
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path "entrepot_vols/dbt_project.yml")) {
    throw "Place ces fichiers à la racine du projet, à côté du dossier entrepot_vols."
}

& docker version --format "{{.Server.Version}}" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Desktop n'est pas démarré ou n'est pas accessible."
}

function New-LocalPassword {
    return ([Guid]::NewGuid().ToString("N") + [Guid]::NewGuid().ToString("N"))
}

$EnvFile = ".env.reproductible"
$Values = @{}
if (Test-Path $EnvFile) {
    foreach ($Line in Get-Content $EnvFile) {
        if ($Line -match "^([^#=]+)=(.*)$") {
            $Values[$Matches[1]] = $Matches[2]
        }
    }
}

if (-not $Values["POSTGRES_PASSWORD"]) { $Values["POSTGRES_PASSWORD"] = New-LocalPassword }
if (-not $Values["METABASE_ADMIN_EMAIL"]) { $Values["METABASE_ADMIN_EMAIL"] = "demo@vols-nyc.test" }
if (-not $Values["METABASE_ADMIN_PASSWORD"]) { $Values["METABASE_ADMIN_PASSWORD"] = New-LocalPassword }
$Values["METABASE_PORT"] = [string]$Port

$Values.GetEnumerator() | Sort-Object Name | ForEach-Object {
    "$($_.Name)=$($_.Value)"
} | Set-Content -Path $EnvFile -Encoding ascii

$Compose = @(
    "compose",
    "--env-file", $EnvFile,
    "-f", "docker-compose.reproductible.yml"
)

Write-Host "Construction et démarrage de l'environnement reproductible..." -ForegroundColor Cyan
& docker @Compose up --build -d
if ($LASTEXITCODE -ne 0) {
    throw "Échec de docker compose up. Consulte les messages ci-dessus."
}

$BaseUrl = "http://localhost:$Port"
$Deadline = (Get-Date).AddMinutes(30)
$Attempt = 0
$DashboardName = "Vols NYC 2013 — Analyse des retards"

Write-Host "Chargement des données, tests dbt et création du dashboard en cours..."
while ((Get-Date) -lt $Deadline) {
    $Attempt++

    $DbtState = & docker inspect --format "{{.State.Status}}|{{.State.ExitCode}}" dbt_reproductible 2>$null
    if ($DbtState -match "^exited\|([1-9][0-9]*)$") {
        & docker @Compose logs --tail 120 postgres dbt
        throw "Le chargement ou dbt a échoué. Les journaux sont affichés ci-dessus."
    }

    $InitState = & docker inspect --format "{{.State.Status}}|{{.State.ExitCode}}" metabase_init_reproductible 2>$null
    if ($InitState -match "^exited\|([1-9][0-9]*)$") {
        & docker @Compose logs --tail 120 metabase metabase-init
        throw "L'initialisation de Metabase a échoué. Les journaux sont affichés ci-dessus."
    }

    try {
        $LoginBody = @{
            username = $Values["METABASE_ADMIN_EMAIL"]
            password = $Values["METABASE_ADMIN_PASSWORD"]
        } | ConvertTo-Json -Compress

        $Login = Invoke-RestMethod `
            -Method Post `
            -Uri "$BaseUrl/api/session" `
            -ContentType "application/json" `
            -Body $LoginBody `
            -TimeoutSec 15

        $Headers = @{ "X-Metabase-Session" = $Login.id }
        $Dashboards = Invoke-RestMethod `
            -Uri "$BaseUrl/api/dashboard" `
            -Headers $Headers `
            -TimeoutSec 15

        $Dashboard = @($Dashboards) |
            Where-Object { $_.name -eq $DashboardName } |
            Select-Object -First 1

        if ($Dashboard) {
            $DashboardUrl = "$BaseUrl/dashboard/$($Dashboard.id)"
            Write-Host ""
            Write-Host "AUTOMATISATION TERMINEE AVEC SUCCES" -ForegroundColor Green
            Write-Host "Dashboard : $DashboardUrl"
            Write-Host "E-mail    : $($Values['METABASE_ADMIN_EMAIL'])"
            Write-Host "Mot de passe local : $($Values['METABASE_ADMIN_PASSWORD'])"
            Write-Host "Ces identifiants sont enregistrés dans .env.reproductible, ignoré par Git."
            exit 0
        }
    }
    catch {
        # Metabase ou l'initialisation n'est pas encore prêt : nouvelle tentative.
    }

    if (($Attempt % 6) -eq 0) {
        Write-Host "Toujours en cours... $($Attempt * 10) secondes écoulées."
    }
    Start-Sleep -Seconds 10
}

& docker @Compose logs --tail 150 postgres dbt metabase metabase-init
throw "Délai d'attente dépassé. Les journaux sont affichés ci-dessus."
