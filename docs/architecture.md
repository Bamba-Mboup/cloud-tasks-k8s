# Architecture et bilan — `cloud-tasks-k8s`

## 1. Vue d'ensemble et flux
Application web de gestion de tâches déployée en local via Docker Compose (`E2`) et sur un cluster Kubernetes `kind` nommé `tasks-cluster`, isolée dans le namespace `tasks-app`.

- **Frontend (`tasks-frontend`)** : Nginx, 2 réplicas (`Running`), sert l'interface et relaie vers l'API.
- **API (`tasks-api`)** : FastAPI, 2 réplicas (`Running`), exposée via le Service `api`.
- **Base de données (`postgres`)** : PostgreSQL `16.6-alpine`, 1 réplica (`Running`), persistée sur `postgres-pvc`.

Flux nominal : `Client / port-forward` → `Service frontend` → `tasks-frontend` → `Service api` → `tasks-api` → `Service postgres` → `postgres` + `postgres-pvc`.

## 2. Choix techniques
- **Configuration et secrets** : séparation via `ConfigMap` (`tasks-config`) et `Secret` (`tasks-secret`).
- **Fiabilité applicative** : sondes de santé, limites de ressources, stratégie `RollingUpdate` et retour arrière `kubectl rollout undo`.
- **Automatisation (`infra\deploy-kind.cmd`)** : détection du cluster `tasks-cluster`, tentative `kind load`, puis repli automatique `docker save` + `ctr -n k8s.io images import --snapshotter=overlayfs -` par flux `stdin` pour contourner l'erreur `content digest ... not found` observée avec Docker Desktop / `kind` sous Windows `cmd.exe`.

## 3. Haute disponibilité et compromis
- **Stateless (`tasks-api`, `tasks-frontend`)** : tolérance à la perte d'un Pod grâce aux 2 réplicas et aux mises à jour progressives.
- **Stateful (`postgres`)** : point unique de défaillance (SPOF) en l'absence de réplication primaire/secondaire ou d'opérateur dédié ; la durabilité repose sur `postgres-pvc` et les sauvegardes SQL.
- **Historique de déploiement** : après un cycle de patch et `rollout undo`, `kubectl rollout history` peut recycler/réaffecter les numéros de révision visibles (révisions `2` et `3` observées lors du test E8).

## 4. Sécurité et limites du périmètre local
- Pas de `NetworkPolicy` stricte ni d'Ingress TLS configurés sur le cluster `kind` local.
- Pas de `metrics-server` installé pour l'autoscaling horizontal (`HPA`).
- Gestion locale des secrets adaptée à un environnement académique, sans KMS/Vault externe.

## 5. Preuves et nettoyage
- Captures et sorties de validation E1–E9 conservées dans `docs\preuves\`.
- Nettoyage après soutenance : `kind delete cluster --name tasks-cluster`.