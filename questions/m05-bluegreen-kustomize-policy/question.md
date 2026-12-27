---
id: m05
title: Blue/green with Kustomize and a NetworkPolicy
topics: kustomize, deployment-strategies, networkpolicy, services
domains: deployment, networking
difficulty: hard
mixed: true
weight: 11
minutes: 14
namespaces: m05-shop, m05-clients, m05-other
source: https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/
---
## Task
Namespace `m05-shop` runs the live "blue" release: Deployment `shop-blue` (`nginx:1.26-alpine`, 2 replicas, Pod labels `app=shop`, `version=blue`) behind Service `shop` (port 80), which selects the blue Pods. The Kustomize base for the shop is in `{{COURSE}}/base` (one Deployment named `shop`, image `nginx:1.26-alpine`, 2 replicas, label `app=shop`). **Do not change anything inside `base/`.**

Namespace `m05-clients` (label `team=web`) has a client Pod `c`. Namespace `m05-other` has Pod `x` and namespace `m05-shop` has Pod `intruder`. All three are busybox Pods for testing.

Roll out the "green" release and lock down access:

1. Create a Kustomize overlay in `{{COURSE}}/green` (with a `kustomization.yaml` that uses `../base`) and apply it with `kubectl apply -k {{COURSE}}/green`. It must produce:
   - Deployment **`shop-green`** in Namespace `m05-shop`
   - image `nginx:1.27-alpine`, 2 replicas
   - the label `version=green` (in addition to `app=shop`) on the Deployment, on its Pod template and in its selector, so that it never selects blue Pods
2. Switch Service `shop` so that it sends traffic **only** to the green Pods (do not recreate the Service; keep port 80).
3. Scale `shop-blue` down to **0** replicas. Keep the Deployment.
4. Create NetworkPolicy `shop-ingress` in `m05-shop` so that, for all Pods of the namespace, ingress is allowed **only** from Pods in namespaces labelled `team=web`, on TCP port 80.

When you are done, `c` can fetch `http://shop.m05-shop.svc.cluster.local`, while `intruder` (same namespace) and `x` (other namespace without the label) cannot.

## Hints
- In an overlay, `nameSuffix`, `namespace`, `labels` (with `includeSelectors: true` and `includeTemplates: true`) and `images` do most of the work. Preview with `k kustomize {{COURSE}}/green`.
- A Deployment's `spec.selector` is immutable, so get the labels right in the overlay before the first apply.
- `k patch svc shop -p '{"spec":{"selector":{"app":"shop","version":"green"}}}'`.
- A NetworkPolicy `from` entry with only a `namespaceSelector` matches every Pod of the selected namespaces. Namespaces always carry the label `kubernetes.io/metadata.name`, but `team=web` is set on `m05-clients` only.
- Test with `k -n m05-clients exec c -- wget -qO- -T 3 shop.m05-shop`.

## Solution
```bash
mkdir -p {{COURSE}}/green
cat > {{COURSE}}/green/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: m05-shop
nameSuffix: -green
resources:
- ../base
labels:
- pairs: {version: green}
  includeSelectors: true
  includeTemplates: true
images:
- name: nginx
  newTag: 1.27-alpine
Y
k apply -k {{COURSE}}/green
k -n m05-shop rollout status deploy shop-green
k -n m05-shop patch svc shop -p '{"spec":{"selector":{"app":"shop","version":"green"}}}'
k -n m05-shop scale deploy shop-blue --replicas=0
```
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: shop-ingress, namespace: m05-shop}
spec:
  podSelector: {}
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector: {matchLabels: {team: web}}
    ports:
    - {protocol: TCP, port: 80}
```
