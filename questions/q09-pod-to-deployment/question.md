---
id: q09
title: Let a Deployment take over the label printer
topics: deployments, securitycontext
difficulty: medium
weight: 7
minutes: 8
namespaces: q09-warehouse
source: https://kubernetes.io/docs/tasks/configure-pod-container/security-context/
---
## Task
Namespace `q09-warehouse` has a Deployment `label-printer` and also a Pod `label-printer-old` that somebody created by hand. Both are running, so every label is printed twice.

The hand-made Pod has some settings that the Deployment does not have yet. Change things so that only the Deployment is left:

1. Bring the Deployment in line with the Pod: give its container the same environment variables and the same volume, mounted at the same path.
2. Run **2** replicas.
3. Harden the container: it runs as user **1500**, Kubernetes must refuse to start it as root, privilege escalation is not allowed and its root filesystem is **read-only**.
4. Delete the Pod `label-printer-old`.

You do not need to write any manifest files.

## Hints
- `k -n q09-warehouse get pod label-printer-old -o yaml` and `k -n q09-warehouse get deploy label-printer -o yaml` let you compare the two.
- `k -n q09-warehouse edit deploy label-printer` changes the Deployment in place.
- The volume has to be declared under `template.spec.volumes` and mounted under `volumeMounts` of the container.
- `k explain pod.spec.containers.securityContext` lists the four fields you need.

## Solution
The Pod has the variable `PAPER=a6` and an `emptyDir` volume at `/queue`. Add both to the Deployment together with the security settings:

```bash
k -n q09-warehouse edit deploy label-printer
```
```yaml
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: printer
        env:
        - name: PAPER
          value: a6
        securityContext:
          runAsUser: 1500
          runAsNonRoot: true
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
        volumeMounts:
        - name: queue
          mountPath: /queue
      volumes:
      - name: queue
        emptyDir: {}
```
```bash
k -n q09-warehouse rollout status deploy label-printer
k -n q09-warehouse delete pod label-printer-old --now
```
The container can still write to `/queue`, because that is a volume and not the root filesystem.
