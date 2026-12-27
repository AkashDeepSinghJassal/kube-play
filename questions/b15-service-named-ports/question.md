---
id: b15
title: Services with named ports
topics: services, networking
domains: networking
difficulty: easy
weight: 4
minutes: 6
namespaces: b15-svc
source: https://kubernetes.io/docs/concepts/services-networking/service/
---
## Task
Deployment `shop` (3 replicas, image `nginx:1.27-alpine`, Pods labelled `app=shop`) runs in Namespace `b15-svc`. Its container exposes port 80 under the **port name** `web`.

Create these Services in `b15-svc`:

1. `shop`: type `ClusterIP`, port `8080`, **targetPort `web`** (the name, not the number), with client-IP session affinity (`sessionAffinity: ClientIP`).
2. `shop-np`: type `NodePort`, port `80`, targetPort `web`, **nodePort `30331`**.
3. `shop-hl`: a **headless** Service for the same Pods, port `80`, targetPort `web`.
4. `legacy`: type `ExternalName`, pointing to `shop.b15-svc.svc.cluster.local`.

Finally write the **number of endpoints** (Pod addresses) that Service `shop` currently has to `{{COURSE}}/eps.txt`, just the number.

## Hints
- `kubectl expose deploy shop --name=... --port=... --target-port=web` is quick; `sessionAffinity` and `nodePort` need a YAML edit or `kubectl patch`.
- A headless Service has `clusterIP: None`.
- `kubectl create service externalname legacy --external-name ...`.
- Endpoints: `kubectl get endpointslices -l kubernetes.io/service-name=shop` or `kubectl get endpoints shop`.

## Solution
```bash
kubectl -n b15-svc apply -f - <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: shop
spec:
  selector:
    app: shop
  sessionAffinity: ClientIP
  ports:
  - port: 8080
    targetPort: web
---
apiVersion: v1
kind: Service
metadata:
  name: shop-np
spec:
  type: NodePort
  selector:
    app: shop
  ports:
  - port: 80
    targetPort: web
    nodePort: 30331
---
apiVersion: v1
kind: Service
metadata:
  name: shop-hl
spec:
  clusterIP: None
  selector:
    app: shop
  ports:
  - port: 80
    targetPort: web
---
apiVersion: v1
kind: Service
metadata:
  name: legacy
spec:
  type: ExternalName
  externalName: shop.b15-svc.svc.cluster.local
Y
kubectl -n b15-svc get endpoints shop        # 3 addresses
echo 3 > {{COURSE}}/eps.txt
```
