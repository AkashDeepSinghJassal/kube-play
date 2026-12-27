---
id: q23
title: Stop the badge printer from restarting
topics: probes, deployments, troubleshooting
difficulty: easy
weight: 4
minutes: 5
namespaces: q23-entrance
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
---
## Task
The badge printer at an office entrance should be restarted by Kubernetes when it hangs, so the Deployment `badge-printer` in Namespace `q23-entrance` has a liveness probe. But now its containers restart again and again, although the web server inside works.

Find out why, and correct the liveness probe of the Deployment. Do not remove it. When you are done, the probe must:

- request the path `/` on port `80` over HTTP
- do the first check after **5** seconds, and then one every **20** seconds
- restart the container after **4** failed checks in a row

Wait for the rollout to finish.

## Hints
- `k -n q23-entrance describe pod` shows the events of a Pod.
- Compare what the probe requests with what the web server can answer.
- `k -n q23-entrance edit deploy badge-printer`. The fields are `initialDelaySeconds`, `periodSeconds` and `failureThreshold`.

## Solution
The events show `Liveness probe failed: HTTP probe failed with statuscode: 404`. Edit the Deployment with `k -n q23-entrance edit deploy badge-printer`:
```yaml
        livenessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 5
          periodSeconds: 20
          failureThreshold: 4
```
```bash
k -n q23-entrance rollout status deploy badge-printer
```
