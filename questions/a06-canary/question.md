---
id: a06
title: Canary release by replica ratio
topics: deployment-strategies, deployments, services, labels
difficulty: hard
weight: 7
minutes: 8
namespaces: a06-shop
source: inspired by https://kubernetes.io/docs/concepts/workloads/management/#canary-deployments
---
## Task
In Namespace `a06-shop` the shop frontend runs as Deployment `shop-stable` (4 replicas, image `nginx:1.26-alpine`, Pod labels `app=shop,track=stable`). Service `shop` (port 80) selects `app=shop` and sends traffic to those Pods.

The team wants to canary `nginx:1.27-alpine` so that roughly **20%** of the traffic reaches the new version. Do this using the replica ratio, without touching the Service or the stable Deployment:

1. Create Deployment `shop-canary` with **1 replica**, image `nginx:1.27-alpine`, container port 80, and Pod labels `app=shop,track=canary`. Its selector must only match its own Pods (the two Deployments must not fight over each other's Pods).
2. Wait until all Pods are ready, then check that Service `shop` now has **5** endpoints: 4 stable and 1 canary.
3. Write the number of Service endpoints that belong to each track to `{{COURSE}}/split.txt`, exactly two lines in this form:
```
stable=<n>
canary=<n>
```
Count the endpoints by looking at the Pods behind the Service, not by assuming.

Do not change Service `shop` or Deployment `shop-stable`.

## Hints
- `k -n a06-shop create deploy shop-canary --image=nginx:1.27-alpine --replicas=1 --dry-run=client -o yaml` gives a start, but `create deploy` labels the Pods `app=shop-canary`. Edit labels and selector.
- Service `shop` selects on `app=shop` only, so any Pod with that label becomes an endpoint.
- `k -n a06-shop get pods -l app=shop -L track` or `k -n a06-shop get endpointslices`.
- `k -n a06-shop get pods -l app=shop,track=stable --no-headers | wc -l`

## Solution
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-canary
  namespace: a06-shop
spec:
  replicas: 1
  selector:
    matchLabels: {app: shop, track: canary}
  template:
    metadata:
      labels: {app: shop, track: canary}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
```
```bash
k -n a06-shop rollout status deploy/shop-canary
k -n a06-shop get pods -l app=shop -L track
k -n a06-shop get endpointslices
printf 'stable=%s\ncanary=%s\n' \
  $(k -n a06-shop get pods -l app=shop,track=stable --no-headers | wc -l | tr -d ' ') \
  $(k -n a06-shop get pods -l app=shop,track=canary --no-headers | wc -l | tr -d ' ') > {{COURSE}}/split.txt
```
