---
id: m07
title: Unstick a rollout blocked by quota and harden it
topics: rollouts, quotas, troubleshooting, securitycontext
domains: deployment, observability, config-security
mixed: true
difficulty: hard
weight: 12
minutes: 15
namespaces: m07-release
source: https://kubernetes.io/docs/concepts/policy/resource-quotas/
---
## Task
Deployment `billing` (3 replicas) in Namespace `m07-release` was just upgraded from `nginx:1.26-alpine` to `nginx:1.27-alpine`, but the rollout never finishes. Service `billing` (port 80) fronts it. The Namespace has ResourceQuota `cap`; **do not change the quota**.

1. Find out why the rollout is stuck. Save the diagnostic output that shows the cause (for example `kubectl describe rs` and/or the Namespace events) to `{{COURSE}}/events.txt`.
2. Fix the Deployment so the rollout completes with image `nginx:1.27-alpine`: lower the container's CPU request to `100m` (the quota stays as it is).
3. Add a readiness probe to the container: `httpGet` on path `/`, port `80`.
4. Harden the container: `allowPrivilegeEscalation: false`, and drop **all** capabilities. The nginx image must still start, so add back only the capabilities it needs to bind port 80 and switch to its worker user: `NET_BIND_SERVICE`, `CHOWN`, `SETGID`, `SETUID`.
5. Wait until the rollout is complete: 3 updated Pods, all Ready, none running the old CPU request.
6. Save the output of `kubectl rollout history` for the Deployment to `{{COURSE}}/history.txt`.

## Hints
- `kubectl rollout status` will hang; look at the ReplicaSets and `kubectl describe rs`.
- Quota usage counts the resource requests of every Pod, and a rolling update needs room for the surge Pod.
- Make all three changes in one edit if you can, so you only create one more revision.
- If new Pods crash right after you drop capabilities, read the container logs.

## Solution
```bash
kubectl -n m07-release get rs
kubectl -n m07-release describe rs > {{COURSE}}/events.txt   # "exceeded quota: cap, requested: requests.cpu=300m ..."
kubectl -n m07-release get events >> {{COURSE}}/events.txt
kubectl -n m07-release edit deploy billing
```
```yaml
        resources:
          requests: {cpu: 100m}
        readinessProbe:
          httpGet: {path: /, port: 80}
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
            add: ["NET_BIND_SERVICE", "CHOWN", "SETGID", "SETUID"]
```
```bash
kubectl -n m07-release rollout status deploy billing
kubectl -n m07-release rollout history deploy billing > {{COURSE}}/history.txt
```
