<#
.SYNOPSIS
Creates MongoDB admin and application Kubernetes Secrets inside the faralpha namespace.

.DESCRIPTION
Generates strong random passwords using a CSPRNG, URL-encodes the application credentials
into the MongoDB connection URI, and pipes Secret manifests directly to kubectl via stdin
so passwords are never written to disk, passed as command-line arguments, or printed.

NOTE: Kubernetes Secrets are base64-encoded by default and are NOT automatically encrypted
at rest in every cluster configuration.
#>
param(
    [string]$Profile = "faralpha",
    [string]$Context = "faralpha",
    [string]$Namespace = "faralpha",
    [string]$AdminUser = "mongo_admin",
    [string]$AppUser = "flask_app",
    [string]$Database = "flask_db",
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function New-RandomPassword {
    param([int]$Length = 28)
    $alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#%^*_-+="
    $bytes = New-Object byte[] $Length
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    $chars = for ($i = 0; $i -lt $Length; $i++) {
        $alphabet[$bytes[$i] % $alphabet.Length]
    }
    return -join $chars
}

function Invoke-Kubectl {
    param([string[]]$KubeArgs)
    if (Get-Command minikube -ErrorAction SilentlyContinue) {
        & minikube -p $Profile kubectl -- --context $Context @KubeArgs
    } elseif (Test-Path "C:\Program Files\Kubernetes\Minikube\minikube.exe") {
        & "C:\Program Files\Kubernetes\Minikube\minikube.exe" -p $Profile kubectl -- --context $Context @KubeArgs
    } else {
        throw "minikube executable not found. Ensure Minikube is installed and on PATH."
    }
}

function Test-SecretExists {
    param([string]$SecretName)
    $null = Invoke-Kubectl -KubeArgs @("get", "secret", $SecretName, "-n", $Namespace, "--ignore-not-found", "-o", "name")
    $res = Invoke-Kubectl -KubeArgs @("get", "secret", $SecretName, "-n", $Namespace, "--ignore-not-found", "-o", "name")
    return [bool]($res -and $res.Trim().Length -gt 0)
}

function ConvertTo-Base64 {
    param([string]$Text)
    return [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($Text))
}

$adminExists = Test-SecretExists -SecretName "mongo-admin-secret"
$appExists = Test-SecretExists -SecretName "mongo-app-secret"

if (($adminExists -or $appExists) -and -not $Force) {
    Write-Output "Secrets already exist in namespace '$Namespace'. Skipping overwrite to avoid mismatching initialized MongoDB data (use -Force to replace)."
    exit 0
}

$adminPassword = New-RandomPassword -Length 28
$appPassword = New-RandomPassword -Length 28
$encodedUser = [System.Uri]::EscapeDataString($AppUser)
$encodedPass = [System.Uri]::EscapeDataString($appPassword)
$appUri = "mongodb://${encodedUser}:${encodedPass}@mongo.${Namespace}.svc.cluster.local:27017/${Database}?authSource=${Database}"

$adminUserB64 = ConvertTo-Base64 $AdminUser
$adminPassB64 = ConvertTo-Base64 $adminPassword
$appUserB64 = ConvertTo-Base64 $AppUser
$appPassB64 = ConvertTo-Base64 $appPassword
$appUriB64 = ConvertTo-Base64 $appUri

$manifest = @"
apiVersion: v1
kind: Secret
metadata:
  name: mongo-admin-secret
  namespace: $Namespace
type: Opaque
data:
  username: $adminUserB64
  password: $adminPassB64
---
apiVersion: v1
kind: Secret
metadata:
  name: mongo-app-secret
  namespace: $Namespace
type: Opaque
data:
  username: $appUserB64
  password: $appPassB64
  uri: $appUriB64
"@

$mk = if (Get-Command minikube -ErrorAction SilentlyContinue) {
    (Get-Command minikube).Source
} else {
    "C:\Program Files\Kubernetes\Minikube\minikube.exe"
}

$manifest | & $mk -p $Profile kubectl -- --context $Context apply -f - | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Failed to apply MongoDB Secrets."
}

# Clear sensitive variables from memory.
Remove-Variable adminPassword, appPassword, encodedPass, appUri, adminPassB64, appPassB64, appUriB64, manifest -ErrorAction SilentlyContinue

Write-Output "Successfully configured mongo-admin-secret and mongo-app-secret in namespace '$Namespace' (values not displayed)."
