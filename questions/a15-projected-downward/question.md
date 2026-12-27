---
id: a15
title: Projected volume, Secret file modes and Downward API
topics: configmaps, secrets, pods, storage
difficulty: hard
mixed: true
weight: 8
minutes: 11
namespaces: a15-proj
source: https://kubernetes.io/docs/concepts/storage/projected-volumes/
---
## Task
Work in Namespace `a15-proj`. The file `{{COURSE}}/banner.txt` already exists.

1. Create ConfigMap `app-cfg` with the literal key `LOG_LEVEL=debug` and a key `banner.txt` whose content comes from the file `{{COURSE}}/banner.txt`.
2. Create generic Secret `db-cred` with `username=app` and `password=S3cr3t-pw`.
3. Create Pod `viewer` (image `busybox:1.36`, command `sleep 1d`, labels `app=viewer` and `tier=ui`) with:
   - exactly **one** volume of your own, of type `projected`, named `bundle` and mounted read-only at `/etc/bundle`, which combines:
     - ConfigMap `app-cfg`, only key `banner.txt`, as file `banner.txt`
     - Secret `db-cred`, only key `password`, as file `creds/password` with file mode `0400`
     - the Downward API: the Pod's labels as file `labels`
   - environment variable `LOG_LEVEL` taken from ConfigMap `app-cfg` key `LOG_LEVEL`
   - environment variables `POD_IP` (the Pod's IP) and `NODE` (the node name) from the Downward API
4. Write the **decoded** value of the `password` key of Secret `db-cred` to `{{COURSE}}/password.txt` (no trailing newline needed).

## Hints
- `k create cm app-cfg --from-literal=... --from-file=banner.txt={{COURSE}}/banner.txt`
- A projected volume has `sources:` (a list); each source is a `configMap`, `secret` or `downwardAPI` block with `items`.
- Per-item mode: `mode: 0400` (octal in YAML; JSON needs 256).
- `fieldRef` paths: `metadata.labels`, `status.podIP`, `spec.nodeName`.
- Check with `k exec viewer -- ls -l /etc/bundle/creds` and `k exec viewer -- env`.

## Solution
```bash
k -n a15-proj create cm app-cfg --from-literal=LOG_LEVEL=debug --from-file=banner.txt={{COURSE}}/banner.txt
k -n a15-proj create secret generic db-cred --from-literal=username=app --from-literal=password=S3cr3t-pw
k -n a15-proj get secret db-cred -o jsonpath='{.data.password}' | base64 -d > {{COURSE}}/password.txt
```
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: viewer
  namespace: a15-proj
  labels:
    app: viewer
    tier: ui
spec:
  containers:
  - name: viewer
    image: busybox:1.36
    command: ["sleep", "1d"]
    env:
    - name: LOG_LEVEL
      valueFrom:
        configMapKeyRef:
          name: app-cfg
          key: LOG_LEVEL
    - name: POD_IP
      valueFrom:
        fieldRef:
          fieldPath: status.podIP
    - name: NODE
      valueFrom:
        fieldRef:
          fieldPath: spec.nodeName
    volumeMounts:
    - name: bundle
      mountPath: /etc/bundle
      readOnly: true
  volumes:
  - name: bundle
    projected:
      sources:
      - configMap:
          name: app-cfg
          items:
          - key: banner.txt
            path: banner.txt
      - secret:
          name: db-cred
          items:
          - key: password
            path: creds/password
            mode: 0400
      - downwardAPI:
          items:
          - path: labels
            fieldRef:
              fieldPath: metadata.labels
```
