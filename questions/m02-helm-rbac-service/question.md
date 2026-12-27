---
id: m02
title: Helm release with RBAC and a Service
topics: helm, rbac, serviceaccounts, services
domains: deployment, config-security, networking
difficulty: hard
mixed: true
weight: 11
minutes: 14
namespaces: m02-inv
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
Namespace `m02-inv` exists and is empty. The Helm repository `kp` is configured on your machine. Set up the `inventory` application:

1. **Helm.** Install chart `kp/webapp` version **1.2.0** as release `inventory` in `m02-inv` with **2 replicas** (the chart's `replicaCount` value). Wait until the release's Deployment is ready.
2. **RBAC.** Create ServiceAccount `inv-sa`, Role `inv-reader` and RoleBinding `inv-reader` in `m02-inv`, so that `inv-sa` can **get and list Pods** and **get ConfigMaps** in that Namespace, and nothing else.
3. **Use the identity.** The chart has no ServiceAccount value, so change the release's Deployment (named `inventory`) after the install so that its Pods run as `inv-sa`. Wait for the rollout to finish.
4. **Service.** Create a `ClusterIP` Service `inventory-lb` in `m02-inv` on port `9000` that forwards to port `80` of the release's Pods. (The chart already creates its own Service `inventory`; leave it as it is.)
5. **Evidence.** Using `kubectl auth can-i` with `--as=system:serviceaccount:m02-inv:inv-sa` and `-n m02-inv`, write four lines to `{{COURSE}}/can.txt`, each being the `yes`/`no` answer, in this order: `list pods`, `get configmaps`, `get secrets`, `delete pods`.

## Hints
- `helm install inventory kp/webapp --version 1.2.0 -n m02-inv --set replicaCount=2 --wait`
- `helm show values kp/webapp --version 1.2.0` lists what the chart can configure.
- `kubectl create role` / `create rolebinding --serviceaccount=m02-inv:inv-sa` are the fast path.
- `kubectl set serviceaccount deploy/inventory inv-sa` triggers a new rollout.
- Release Pods carry the label `app.kubernetes.io/instance=inventory`; `kubectl expose` or a YAML Service with that selector works.

## Solution
```bash
N="-n m02-inv"
helm install inventory kp/webapp --version 1.2.0 $N --set replicaCount=2 --wait
kubectl $N create serviceaccount inv-sa
kubectl $N create role inv-reader --verb=get,list --resource=pods
kubectl $N patch role inv-reader --type=json -p '[{"op":"add","path":"/rules/-","value":{"apiGroups":[""],"resources":["configmaps"],"verbs":["get"]}}]'
kubectl $N create rolebinding inv-reader --role=inv-reader --serviceaccount=m02-inv:inv-sa
kubectl $N set serviceaccount deploy/inventory inv-sa
kubectl $N rollout status deploy/inventory
kubectl $N apply -f - <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: inventory-lb
spec:
  selector:
    app.kubernetes.io/instance: inventory
  ports:
  - port: 9000
    targetPort: 80
Y
for r in "list pods" "get configmaps" "get secrets" "delete pods"; do
  kubectl $N auth can-i $r --as=system:serviceaccount:m02-inv:inv-sa
done > {{COURSE}}/can.txt
```
