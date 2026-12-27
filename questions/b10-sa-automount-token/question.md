---
id: b10
title: ServiceAccount token automount and projected tokens
topics: serviceaccounts, security
domains: config-security
difficulty: easy
weight: 4
minutes: 5
namespaces: b10-tokens
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/
---
## Task
Namespace `b10-tokens` contains ServiceAccount `reader` and Pod `legacy` (image `busybox:1.36`, uses `reader`), which currently gets an API token mounted automatically.

1. Configure ServiceAccount `reader` so that Pods using it do **not** get an API token mounted by default.
2. Create Pod `p-off` (image `nginx:1.27-alpine`, ServiceAccount `reader`) with no other settings. It must have no API token mounted.
3. Create Pod `p-on` (image `nginx:1.27-alpine`, ServiceAccount `reader`) that **does** get the API token mounted, by overriding the ServiceAccount setting in the Pod spec.
4. Create Pod `p-proj` (image `busybox:1.36`, command `sleep 1d`, ServiceAccount `reader`, automount disabled) with a **projected** `serviceAccountToken` volume (audience `vault`, `expirationSeconds` 3600, path `token`) mounted at `/var/run/secrets/vault`.
5. Recreate Pod `legacy` (same image, command `sleep 1d`, ServiceAccount `reader`) so that it has no API token.

All Pods must be Running.

## Hints
- `automountServiceAccountToken` exists on both the ServiceAccount and the Pod spec; the Pod's value wins.
- A Pod's spec is mostly immutable, so `legacy` has to be deleted and recreated.
- Projected volumes use `sources: - serviceAccountToken: {audience, expirationSeconds, path}`.

## Solution
```bash
kubectl -n b10-tokens patch sa reader -p '{"automountServiceAccountToken": false}'
kubectl -n b10-tokens delete pod legacy
```
```yaml
apiVersion: v1
kind: Pod
metadata: {name: p-on, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  automountServiceAccountToken: true
  containers: [{name: web, image: "nginx:1.27-alpine"}]
---
apiVersion: v1
kind: Pod
metadata: {name: p-proj, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  automountServiceAccountToken: false
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "1d"]
    volumeMounts: [{name: vault-token, mountPath: /var/run/secrets/vault, readOnly: true}]
  volumes:
  - name: vault-token
    projected:
      sources:
      - serviceAccountToken: {audience: vault, expirationSeconds: 3600, path: token}
```
`p-off` and the recreated `legacy` are plain Pods using `serviceAccountName: reader`.
