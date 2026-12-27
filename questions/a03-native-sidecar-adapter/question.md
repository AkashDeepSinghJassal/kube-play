---
id: a03
title: Native sidecar log adapter
topics: multi-container, sidecars, initcontainers, logging
difficulty: hard
weight: 7
minutes: 10
namespaces: a03-orbit
source: https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/
---
## Task
In Namespace `a03-orbit` create a Pod `app` (all containers use image `busybox:1.36`) with one `emptyDir` volume mounted at `/logs` in every container:

1. An init container `prep` that runs to completion first and writes the text `ready` into `/logs/init.txt`.
2. A **native sidecar** container `log-adapter`: it starts before the main container, keeps running next to it for the whole Pod lifetime, and is restarted if it dies. It must follow `/logs/raw.log` and, for every line `<text>` appended there, append the line `{"line":"<text>"}` to `/logs/json.log`. Use this shell script as is (run it with `sh -c`):
   ```
   touch /logs/raw.log
   tail -n +1 -F /logs/raw.log | while read l; do echo "{\"line\":\"$l\"}" >> /logs/json.log; done
   ```
3. The main container `writer` that appends one line `event <unix-timestamp>` (for example `event 1735689600`) to `/logs/raw.log` every 2 seconds, forever. Use this shell script as is (run it with `sh -c`):
   ```
   while true; do echo "event $(date +%s)" >> /logs/raw.log; sleep 2; done
   ```

The Pod must become `Running` with all containers ready. Save your manifest as `{{COURSE}}/app.yaml`.

## Hints
- A native sidecar is an entry in `initContainers` with `restartPolicy: Always`.
- Put each script in the manifest with a YAML block scalar, so that no quotes need escaping: `command: ["sh", "-c"]`, then `args:` with one item `- |` and the script indented below it.
- `k exec app -c writer -- cat /logs/json.log` to check.

## Solution
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: a03-orbit
spec:
  volumes:
  - name: logs
    emptyDir: {}
  initContainers:
  - name: prep
    image: busybox:1.36
    command: ["sh", "-c", "echo ready > /logs/init.txt"]
    volumeMounts: [{name: logs, mountPath: /logs}]
  - name: log-adapter
    image: busybox:1.36
    restartPolicy: Always
    command:
    - sh
    - -c
    - |
      touch /logs/raw.log
      tail -n +1 -F /logs/raw.log | while read l; do echo "{\"line\":\"$l\"}" >> /logs/json.log; done
    volumeMounts: [{name: logs, mountPath: /logs}]
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sh", "-c", "while true; do echo \"event $(date +%s)\" >> /logs/raw.log; sleep 2; done"]
    volumeMounts: [{name: logs, mountPath: /logs}]
```
