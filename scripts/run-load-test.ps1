<#
.SYNOPSIS
Launches a temporary in-cluster load generator pod targeting flask-service DNS.

.DESCRIPTION
Mounts scripts/load-test-flask.py into a temporary ConfigMap and runs it using the
already-loaded flask-mongodb-app:v1.0.0 image (Python 3.10 stdlib only). Automatically
cleans up the temporary pod and ConfigMap after printing JSON load statistics.
#>
param(
    [string]$Profile = "faralpha",
    [string]$Context = "faralpha",
    [string]$Namespace = "faralpha",
    [string]$TargetUrl = "http://flask-service.faralpha.svc.cluster.local:5000/",
    [int]$Concurrency = 16,
    [int]$DurationSeconds = 120,
    [string]$PodName = "flask-loadgen"
)

$ErrorActionPreference = "Stop"
$mk = if (Get-Command minikube -ErrorAction SilentlyContinue) {
    (Get-Command minikube).Source
} else {
    "C:\Program Files\Kubernetes\Minikube\minikube.exe"
}
$scriptPath = Join-Path $PSScriptRoot "load-test-flask.py"
$cmName = "$PodName-script"

try {
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace delete pod $PodName --ignore-not-found | Out-Null
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace delete configmap $cmName --ignore-not-found | Out-Null
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace create configmap $cmName --from-file=load-test-flask.py=$scriptPath | Out-Null

    $podYaml = @"
apiVersion: v1
kind: Pod
metadata:
  name: $PodName
  namespace: $Namespace
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  containers:
    - name: loadgen
      image: flask-mongodb-app:v1.0.0
      imagePullPolicy: IfNotPresent
      command: ["python", "/scripts/load-test-flask.py", "--url", "$TargetUrl", "--concurrency", "$Concurrency", "--duration", "$DurationSeconds"]
      volumeMounts:
        - name: script
          mountPath: /scripts
          readOnly: true
      resources:
        requests:
          cpu: "200m"
          memory: "64M"
        limits:
          cpu: "1000m"
          memory: "128M"
  volumes:
    - name: script
      configMap:
        name: $cmName
"@
    $podYaml | & $mk -p $Profile kubectl -- --context $Context apply -f - | Out-Null
    $waitSec = $DurationSeconds + 60
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace wait --for=jsonpath='{.status.phase}'=Succeeded "pod/$PodName" "--timeout=${waitSec}s" | Out-Null
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace logs $PodName
} finally {
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace delete pod $PodName --ignore-not-found | Out-Null
    & $mk -p $Profile kubectl -- --context $Context -n $Namespace delete configmap $cmName --ignore-not-found | Out-Null
}
