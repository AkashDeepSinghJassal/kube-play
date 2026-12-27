---
id: a11
title: Startup probe for a slow starter
topics: probes, deployments, troubleshooting
difficulty: medium
weight: 6
minutes: 7
namespaces: a11-probes
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
---
## Task
Deployment `slow` in Namespace `a11-probes` (2 replicas, container `web`, image `nginx:1.27-alpine`) takes about 30 seconds before nginx starts listening. Its Pods are restarted over and over by the liveness probe and never become Ready.

Fix the Deployment **without** weakening or removing the existing liveness probe (do not raise its thresholds or delays):

1. Add a **startupProbe** to container `web` that runs `test -f /tmp/started` (exec). It checks every **5** seconds and tolerates **12** failures.
2. Add a **readinessProbe** to `web`: `httpGet` path `/` port `80`.
3. Keep the liveness probe (`httpGet` path `/` port `80`) as it is.
4. Write the maximum number of seconds the startup probe now allows (period x failures) to `{{COURSE}}/budget.txt`, as a plain number.

Both replicas must end up `1/1` Ready with no restarts.

## Hints
- `k -n a11-probes describe pod` shows the `Liveness probe failed` events and the restart reason.
- A startupProbe disables liveness and readiness checks until it succeeds once.
- `k -n a11-probes edit deploy slow`, or `k patch` with a strategic-merge patch (containers merge by `name`).
- Remember the rollout needs ~40s before the new Pods are Ready.

## Solution
```bash
k -n a11-probes edit deploy slow
```
Add to the `web` container:
```yaml
        startupProbe:
          exec:
            command: ["test", "-f", "/tmp/started"]
          periodSeconds: 5
          failureThreshold: 12
        readinessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 5
```
```bash
echo 60 > {{COURSE}}/budget.txt
k -n a11-probes rollout status deploy/slow
```
