---
id: q16
title: Make the stadium's gate log visible
topics: sidecars, logging, multi-container, troubleshooting
difficulty: medium
weight: 8
minutes: 9
namespaces: q16-stadium
source: https://kubernetes.io/docs/concepts/cluster-administration/logging/#sidecar-container-with-logging-agent
---
## Task
The Deployment `turnstiles` in Namespace `q16-stadium` counts visitors at the gates of a stadium. Its container `counter` writes everything to the file `/data/gates.log`. A second container, `gate-log`, was added to print that file, but `kubectl logs` for `gate-log` shows none of the gate lines.

1. Fix the Deployment so that the container `gate-log` (image `busybox:1.36`) prints the gate log to its standard output. Do not change the container `counter`. Wait until the Deployment is ready.
2. One gate is jammed. Find it in the logs of `gate-log`, and write only its **number** to `{{COURSE}}/jammed.txt`.

## Hints
- Read the logs of `gate-log`, then compare the two containers in `k -n q16-stadium get deploy turnstiles -o yaml`.
- A sidecar can only read a file of another container if both mount the same volume.
- Look at which volume each container mounts, and at the exact file name in each command. There is more than one mistake.
- `k -n q16-stadium edit deploy turnstiles`. The jam message appears about ten seconds after a new Pod starts.

## Solution
`gate-log` mounts another `emptyDir` than `counter` (`cache` instead of `data`), and it reads `gate.log` instead of `gates.log`. Edit the Deployment with `k -n q16-stadium edit deploy turnstiles` so that the container looks like this:
```yaml
      - name: gate-log
        image: busybox:1.36
        command: ["sh", "-c", "tail -n+1 -F /data/gates.log"]
        volumeMounts:
        - name: data
          mountPath: /data
```
```bash
k -n q16-stadium rollout status deploy turnstiles
k -n q16-stadium logs deploy/turnstiles -c gate-log | grep JAMMED
echo 27 > {{COURSE}}/jammed.txt
```
