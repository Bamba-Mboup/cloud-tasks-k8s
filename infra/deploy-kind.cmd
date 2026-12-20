@echo off
setlocal enabledelayedexpansion

set CLUSTER_NAME=tasks-cluster
set NAMESPACE=tasks-app
set IMG_API=cloud-tasks-k8s-api:latest
set IMG_FRONT=cloud-tasks-k8s-frontend:latest
set IMG_DB=postgres:16.6-alpine

set CLUSTER_EXISTS=0
for /f "tokens=*" %%c in ('kind get clusters 2^>nul') do (
  if "%%c"=="%CLUSTER_NAME%" set CLUSTER_EXISTS=1
)

if "%CLUSTER_EXISTS%"=="0" (
  echo [INFO] Creation du cluster kind %CLUSTER_NAME%...
  kind create cluster --name %CLUSTER_NAME% || exit /b 1
) else (
  echo [INFO] Cluster %CLUSTER_NAME% deja present.
)

echo [INFO] Chargement des images dans kind...
kind load docker-image %IMG_API% %IMG_FRONT% %IMG_DB% --name %CLUSTER_NAME%
if errorlevel 1 (
  echo [WARN] kind load a echoue, repli via docker save + ctr stdin...
  for %%I in (%IMG_API% %IMG_FRONT% %IMG_DB%) do (
    echo [INFO] Import de %%I...
    docker save %%I | docker exec -i %CLUSTER_NAME%-control-plane ctr -n k8s.io images import --snapshotter=overlayfs - || exit /b 1
  )
)

echo [INFO] Application des manifestes Kubernetes...
kubectl apply -f k8s\00-namespace.yaml || exit /b 1
kubectl apply -f k8s\10-config-secret.yaml || exit /b 1
kubectl apply -f k8s\20-postgres.yaml || exit /b 1
kubectl rollout status deployment/postgres -n %NAMESPACE% --timeout=180s || exit /b 1
kubectl apply -f k8s\30-api.yaml || exit /b 1
kubectl apply -f k8s\40-frontend.yaml || exit /b 1
kubectl rollout status deployment/tasks-api -n %NAMESPACE% --timeout=180s || exit /b 1
kubectl rollout status deployment/tasks-frontend -n %NAMESPACE% --timeout=180s || exit /b 1

echo [OK] Deploiement termine.
kubectl get pods -n %NAMESPACE% -o wide