# cloud-tasks-k8s

Application web de gestion de t�ches (FastAPI, Nginx, PostgreSQL) d�ploy�e en local avec Docker Compose et sur un cluster `kind` Kubernetes.

## Pr�requis
- Docker Desktop / moteur Docker
- `kind` et `kubectl`
- Environnement test� : Windows `cmd.exe`, cluster `tasks-cluster`

## D�veloppement local (E2)
```cmd
docker compose up -d --build
docker compose down
```

## D�ploiement automatis� Kubernetes (E9)
1. Construire ou r�cup�rer les images :
```cmd
docker build -t cloud-tasks-k8s-api:latest services\api
docker build -t cloud-tasks-k8s-frontend:latest services\frontend
docker pull postgres:16.6-alpine
```
2. Lancer le script :
```cmd
infra\deploy-kind.cmd
```
Le script cr�e le cluster si absent, charge les images (avec repli `docker save` + `ctr` dans le noud si `kind load` �choue), applique `k8s/` dans l'ordre et attend la disponibilit� des d�ploiements.

## V�rifications
```cmd
kubectl get pods -n tasks-app -o wide
kubectl get pvc -n tasks-app
kubectl rollout history deployment/tasks-api -n tasks-app
```

## Nettoyage
```cmd
kind delete cluster --name tasks-cluster
```