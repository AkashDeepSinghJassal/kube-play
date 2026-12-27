---
id: b01
title: Share scratch space with emptyDir volumes
topics: storage, volumes, pods
domains: design-build
difficulty: easy
weight: 4
minutes: 5
namespaces: b01-scratch
cleanup:
source: https://kubernetes.io/docs/concepts/storage/volumes/#emptydir
---
## Task
Namespace `b01-scratch` exists. The file `{{COURSE}}/scratch.yaml` holds an unfinished Pod manifest for a Pod named `scratch`. Complete it and apply it so that Pod `scratch` in Namespace `b01-scratch` runs **two** containers, both using image `busybox:1.36` and both kept alive with `sleep 3600`:

- container `writer`
- container `reader`

Volumes:

1. An `emptyDir` volume named `shared` with a size limit of `50Mi`, mounted at `/data` in **both** containers.
2. An `emptyDir` volume named `fast` backed by memory (`medium: Memory`) with a size limit of `16Mi`, mounted at `/fast` in the `writer` container **only**.

When the `writer` container starts, it must write the text `hello` to the file `/data/msg` and then keep running. Use the shell command `echo hello > /data/msg; sleep 3600` (run it with `sh -c`).

Finally, run `cat /data/msg` inside the `reader` container and save its output to `{{COURSE}}/msg.txt`.

## Hints
- A Pod's volumes cannot be changed after creation; delete and re-create the Pod.
- `emptyDir: {medium: Memory, sizeLimit: 16Mi}`
- The `writer` command can be `sh -c 'echo hello > /data/msg; sleep 3600'`.
- `k -n b01-scratch exec scratch -c reader -- cat /data/msg > {{COURSE}}/msg.txt`

## Solution
```bash
k -n b01-scratch delete pod scratch --force --grace-period=0
```
```yaml
apiVersion: v1
kind: Pod
metadata: {name: scratch, namespace: b01-scratch}
spec:
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sh", "-c", "echo hello > /data/msg; sleep 3600"]
    volumeMounts:
    - {name: shared, mountPath: /data}
    - {name: fast, mountPath: /fast}
  - name: reader
    image: busybox:1.36
    command: ["sleep", "3600"]
    volumeMounts:
    - {name: shared, mountPath: /data}
  volumes:
  - name: shared
    emptyDir: {sizeLimit: 50Mi}
  - name: fast
    emptyDir: {medium: Memory, sizeLimit: 16Mi}
```
```bash
k apply -f {{COURSE}}/scratch.yaml
k -n b01-scratch wait pod/scratch --for=condition=Ready
k -n b01-scratch exec scratch -c reader -- cat /data/msg > {{COURSE}}/msg.txt
```
