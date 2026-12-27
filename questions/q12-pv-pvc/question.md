---
id: q12
title: Get the museum archive connected
topics: storage, pv-pvc, deployments, troubleshooting
difficulty: medium
weight: 8
minutes: 8
namespaces: q12-museum
cleanup: pv/q12-museum-pv
source: https://kubernetes.io/docs/concepts/storage/persistent-volumes/
---
## Task
A museum keeps scans on a disk that an administrator prepared as the PersistentVolume `q12-museum-pv`. In Namespace `q12-museum` the claim `scans` should use this volume, but it stays `Pending`. The website, Deployment `gallery`, may read the scans but never change them.

1. Find out why the claim does not bind. Then delete it and create it again with the name `scans`, asking for **300Mi**, so that it binds to `q12-museum-pv`. Do **not** change the PersistentVolume.
2. Make the Deployment `gallery` mount the claim **read-only** at `/usr/share/nginx/html/scans`.

The claim must be `Bound`, and both replicas of `gallery` must be ready.

## Hints
- Compare `k get pv q12-museum-pv -o yaml` with `k -n q12-museum get pvc scans -o yaml`.
- A claim binds only to a volume that has the same `storageClassName`, offers the requested access mode and is large enough.
- There are two differences. Most fields of a claim cannot be changed, so create it again.
- `readOnly` is a field of the volume mount.

## Solution
The claim asks for the class `museum` (the volume has `museum-disk`) and for `ReadWriteOnce` (the volume offers only `ReadWriteMany`).

```bash
k -n q12-museum delete pvc scans
k apply -f scans.yaml          # the claim below
k -n q12-museum edit deploy gallery
```
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: scans
  namespace: q12-museum
spec:
  accessModes: ["ReadWriteMany"]
  storageClassName: museum-disk
  resources:
    requests:
      storage: 300Mi
```
In the Deployment, under `spec.template.spec`:
```yaml
      containers:
      - name: nginx
        volumeMounts:
        - name: scans
          mountPath: /usr/share/nginx/html/scans
          readOnly: true
      volumes:
      - name: scans
        persistentVolumeClaim:
          claimName: scans
```
