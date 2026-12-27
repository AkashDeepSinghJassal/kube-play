---
id: q13
title: Storage that is created on demand
topics: storage, storageclass, pv-pvc
difficulty: medium
weight: 7
minutes: 7
namespaces: q13-darkroom
cleanup: storageclass/q13-ondemand
source: https://kubernetes.io/docs/concepts/storage/storage-classes/
---
## Task
A photo lab wants storage that is created only when it is needed. In Namespace `q13-darkroom` the claim `negatives` is `Pending`, because it asks for a StorageClass `q13-ondemand` that does not exist yet.

1. Create the StorageClass `q13-ondemand`:
   - it uses the same provisioner as the default StorageClass of this cluster
   - a volume is created only **when a Pod uses the claim**
   - a volume is **kept** after its claim is deleted
   - volumes are allowed to be expanded
2. Create a Pod `lab` in `q13-darkroom` with image `busybox:1.36` and command `sleep 1d`, which mounts the claim `negatives` at `/film`.
3. The claim must become `Bound`. Write the name of the PersistentVolume that was created for it to `{{COURSE}}/volume-name.txt`.

Do not change the claim.

## Hints
- `k get storageclass` marks the default class and shows its provisioner.
- `k explain storageclass` lists the fields. They are at the top level, not under `spec`.
- You need `volumeBindingMode`, `reclaimPolicy` and `allowVolumeExpansion`.
- `k -n q13-darkroom get pvc` shows the name of the volume in the column `VOLUME`.

## Solution
```bash
k get storageclass                      # the default class uses rancher.io/local-path
```
```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: q13-ondemand
provisioner: rancher.io/local-path
volumeBindingMode: WaitForFirstConsumer
reclaimPolicy: Retain
allowVolumeExpansion: true
---
apiVersion: v1
kind: Pod
metadata:
  name: lab
  namespace: q13-darkroom
spec:
  containers:
  - name: lab
    image: busybox:1.36
    command: ["sleep", "1d"]
    volumeMounts:
    - name: film
      mountPath: /film
  volumes:
  - name: film
    persistentVolumeClaim:
      claimName: negatives
```
```bash
k apply -f darkroom.yaml       # the objects above
k -n q13-darkroom wait pod/lab --for=condition=Ready --timeout=90s
k -n q13-darkroom get pvc negatives -o jsonpath='{.spec.volumeName}' > {{COURSE}}/volume-name.txt
```
