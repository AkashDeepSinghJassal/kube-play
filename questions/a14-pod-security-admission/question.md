---
id: a14
title: Pod Security Admission blocks a Deployment
topics: security, securitycontext, troubleshooting
difficulty: hard
weight: 7
minutes: 9
namespaces: a14-psa
source: https://kubernetes.io/docs/concepts/security/pod-security-admission/
---
## Task
Namespace `a14-psa` enforces the Pod Security Standard `restricted` through its labels. Deployment `blocked` (2 replicas, container `app`, image `busybox:1.36`, command `sleep 1d`) has **0** Pods.

1. Find out why the Pods are rejected. Save the admission error that the ReplicaSet reports (the message containing `violates PodSecurity`, e.g. from `kubectl describe rs` or the ReplicaSet's `ReplicaFailure` condition) to `{{COURSE}}/violations.txt`.
2. Fix the Deployment's Pod template so that both replicas run. The container must keep its image, command and the mount at `/host-logs` (the data there may become non-persistent).
3. Do **not** change the Namespace labels and do not lower the policy.

## Hints
- `k -n a14-psa describe rs` (Events) or `k -n a14-psa get events`.
- `restricted` needs: no privileged / host namespaces / hostPath volumes / extra capabilities, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `runAsNonRoot: true` with a non-root user, seccomp `RuntimeDefault` (or Localhost).
- `k label --dry-run=server` is a quick way to check a Namespace policy against existing Pods, but here you only edit the Deployment.

## Solution
```bash
k -n a14-psa describe rs | grep -m1 'violates PodSecurity' > {{COURSE}}/violations.txt
k -n a14-psa edit deploy blocked
```
Pod template after the fix:
```yaml
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep", "1d"]
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
        volumeMounts:
        - name: logs
          mountPath: /host-logs
      volumes:
      - name: logs
        emptyDir: {}
```
Remove `privileged`, `hostNetwork`, the added capability and the `hostPath` volume.
