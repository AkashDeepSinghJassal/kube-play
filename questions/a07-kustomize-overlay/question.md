---
id: a07
title: Kustomize prod overlay
topics: kustomize, yaml-authoring, deployments
difficulty: hard
weight: 8
minutes: 10
namespaces: a07-kust-prod
source: inspired by https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/
---
## Task
A Kustomize base for the `web` app (a Deployment and a Service, both named `web`) already exists in `{{COURSE}}/base`. **Do not modify the base.** Namespace `a07-kust-prod` already exists.

Create an overlay in `{{COURSE}}/overlays/prod` (a `kustomization.yaml`, plus any patch files you need) that, on top of the base:

1. deploys into Namespace `a07-kust-prod`
2. prefixes all resource names with `prod-`
3. adds the label `env=prod` to all resources (and their Pods)
4. runs **3** replicas
5. overrides the container image to `nginx:1.27-alpine`
6. patches the container `web` to request `cpu: 50m` and `memory: 32Mi`

Then:

- Apply the overlay to the cluster with Kustomize and wait until Deployment `prod-web` is rolled out.
- Write the fully rendered manifest of the overlay (what Kustomize outputs, not the kustomization file) to `{{COURSE}}/rendered.yaml`.

## Hints
- `kubectl kustomize <dir>` renders, `kubectl apply -k <dir>` applies.
- In the overlay: `resources: [../../base]`.
- Transformers: `namespace`, `namePrefix`, `labels` (or `commonLabels`), `replicas`, `images`, `patches`.
- `replicas` and `images` refer to the **original** names (`web`, `nginx`). `images` takes `name`, `newTag`.
- A strategic merge patch only needs `kind`, `name` and the changed container fields; the container is matched by `name: web`.

## Solution
`{{COURSE}}/overlays/prod/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- ../../base
namespace: a07-kust-prod
namePrefix: prod-
labels:
- pairs:
    env: prod
  includeSelectors: true
replicas:
- name: web
  count: 3
images:
- name: nginx
  newTag: 1.27-alpine
patches:
- path: resources.yaml
```
`{{COURSE}}/overlays/prod/resources.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  template:
    spec:
      containers:
      - name: web
        resources:
          requests:
            cpu: 50m
            memory: 32Mi
```
```bash
cd {{COURSE}}
kubectl kustomize overlays/prod > rendered.yaml
kubectl apply -k overlays/prod
kubectl -n a07-kust-prod rollout status deploy/prod-web
```
