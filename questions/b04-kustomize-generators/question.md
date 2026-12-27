---
id: b04
title: Kustomize generators and patches
topics: kustomize, configmaps, yaml-authoring
domains: deployment
difficulty: hard
weight: 9
minutes: 11
namespaces: b04-kust
source: https://kubernetes.io/docs/tasks/manage-kubernetes-objects/kustomization/
---
## Task
A Kustomize base already exists in `{{COURSE}}/base`: a Deployment `web` (image `nginx:1.26-alpine`, container port 80) and a Service `web`. **Do not modify the base.** An empty directory `{{COURSE}}/overlay` is ready for your overlay. Namespace `b04-kust` already exists.

Create `{{COURSE}}/overlay/kustomization.yaml` (plus any other files you need in `overlay/`) that, on top of the base:

1. deploys everything into Namespace `b04-kust`
2. generates a ConfigMap `web-cfg` with the literal `MODE=prod` **and** the key `app.properties`, taken from a file `{{COURSE}}/overlay/app.properties` that you write with the single line `tier=gold`
3. generates a Secret `web-sec` with the literal `token=abc123`
4. mounts ConfigMap `web-cfg` at `/etc/app` in the `web` container, and exposes its key `MODE` as the environment variable `MODE` (use `configMapKeyRef`)
5. patches the Deployment to run **3** replicas and names the container port `http` (port 80)
6. overrides the image to `nginx:1.27-alpine` using the `images` transformer

Apply the overlay with `kubectl apply -k` and wait until Deployment `web` is rolled out. Save the output of `kubectl kustomize {{COURSE}}/overlay` to `{{COURSE}}/rendered.yaml`.

## Hints
- `configMapGenerator` supports `literals` and `files`; generated names get a hash suffix, and Kustomize rewrites references to them automatically if they use the generator's name.
- `secretGenerator` works the same way.
- A strategic merge patch (`patches: - path: ...`) can add `env`, `volumeMounts`, `volumes` and `ports`; containers are merged by `name`.
- `images:` takes `name: nginx`, `newTag: 1.27-alpine`.
- `kubectl kustomize <dir>` renders; `kubectl apply -k <dir>` applies.

## Solution
`{{COURSE}}/overlay/app.properties`:
```
tier=gold
```
`{{COURSE}}/overlay/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: b04-kust
resources:
- ../base
configMapGenerator:
- name: web-cfg
  literals:
  - MODE=prod
  files:
  - app.properties
secretGenerator:
- name: web-sec
  literals:
  - token=abc123
images:
- name: nginx
  newTag: 1.27-alpine
patches:
- path: patch.yaml
```
`{{COURSE}}/overlay/patch.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: web
        ports:
        - containerPort: 80
          name: http
        env:
        - name: MODE
          valueFrom:
            configMapKeyRef:
              name: web-cfg
              key: MODE
        volumeMounts:
        - name: cfg
          mountPath: /etc/app
      volumes:
      - name: cfg
        configMap:
          name: web-cfg
```
```bash
cd {{COURSE}}
kubectl apply -k overlay
kubectl kustomize overlay > rendered.yaml
kubectl -n b04-kust rollout status deploy/web
```
