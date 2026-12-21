$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$bundle = Join-Path $projectRoot '.artifacts\fraud-detection-v1.zip'
if (-not (Test-Path $bundle -PathType Leaf)) {
    throw "No existe el bundle local: $bundle. Ejecuta primero release_bundle.py build."
}

$bundleSha = (Get-FileHash $bundle -Algorithm SHA256).Hash.ToLowerInvariant()
$suffix = [guid]::NewGuid().ToString('N').Substring(0, 10)
$containerName = "fraud-rustfs-$suffix"
$bucket = "fraud-release-$suffix"
$accessKey = "fraudlocal$suffix"
$secretKey = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
$listener.Start()
$port = [int]$listener.LocalEndpoint.Port
$listener.Stop()
$containerId = $null

try {
    $containerId = (
        docker run --detach --rm `
            --name $containerName `
            --publish "127.0.0.1:${port}:9000" `
            --env 'RUSTFS_VOLUMES=/data' `
            --env 'RUSTFS_ADDRESS=0.0.0.0:9000' `
            --env "RUSTFS_ACCESS_KEY=$accessKey" `
            --env "RUSTFS_SECRET_KEY=$secretKey" `
            rustfs/rustfs:latest
    ).Trim()
    if ($LASTEXITCODE -ne 0 -or -not $containerId) {
        throw 'No se pudo iniciar RustFS local.'
    }

    $endpoint = "http://127.0.0.1:$port"
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $health = Invoke-WebRequest `
                -Uri "$endpoint/health/ready" `
                -TimeoutSec 3 `
                -UseBasicParsing
            if ($health.StatusCode -eq 200) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ready) {
        docker logs $containerId
        throw 'RustFS local no quedó listo en 60 segundos.'
    }

    $env:OBJECT_STORE_ENDPOINT = $endpoint
    $env:OBJECT_STORE_BUCKET = $bucket
    $env:S3_ACCESS_KEY = $accessKey
    $env:S3_SECRET_KEY = $secretKey

    Set-Location $projectRoot
    py -3.12 scripts\s3_object_store_smoke.py `
        --bundle $bundle `
        --sha256 $bundleSha
    if ($LASTEXITCODE -ne 0) {
        throw 'Falló la prueba de publicación/recuperación del bundle.'
    }
} finally {
    Remove-Item Env:\OBJECT_STORE_ENDPOINT -ErrorAction SilentlyContinue
    Remove-Item Env:\OBJECT_STORE_BUCKET -ErrorAction SilentlyContinue
    Remove-Item Env:\S3_ACCESS_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:\S3_SECRET_KEY -ErrorAction SilentlyContinue
    if ($containerId) {
        docker stop $containerId | Out-Null
    }
}
