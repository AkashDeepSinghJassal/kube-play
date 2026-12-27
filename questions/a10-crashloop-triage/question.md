---
id: a10
title: Triage three broken Pods
topics: troubleshooting, logging, pods
difficulty: hard
mixed: true
weight: 8
minutes: 12
namespaces: a10-triage
source: inspired by https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/
---
## Task
Namespace `a10-triage` has four Pods: `p1`, `p2`, `p3` and `ok`. Three of them are broken, `ok` is healthy.

1. Find out why each of `p1`, `p2` and `p3` is not Running and fix it so that all three become Running and Ready. Recreating a Pod is allowed. Keep the container images and commands as they are, except where the image itself is the problem.
   - `p1` expects an environment variable `MODE`. Its value must come from the existing ConfigMap `p1-cfg`.
2. Classify the root cause of each Pod and write one line per Pod to `{{COURSE}}/causes.txt`, using exactly these words:
   - `p1=<config|image|resources>`
   - `p2=<config|image|resources>`
   - `p3=<config|image|resources>`
3. Without restarting Pod `ok`, attach an **ephemeral debug container** with image `busybox:1.36` to it, and use it to fetch `http://localhost` (the nginx in `ok` shares the network namespace). Save what the fetch prints to `{{COURSE}}/debug.txt`.

## Hints
- `k -n a10-triage get pods`, then `describe` (Events) and `logs` for each broken Pod.
- Pod specs are mostly immutable: `k get pod p1 -o yaml > p1.yaml`, edit, `k replace --force -f p1.yaml` (or delete and apply).
- `Pending` plus a scheduling event means no node can satisfy the request. Compare `k describe node` capacity with the Pod's requests.
- `k debug <pod> --image=<img> -i -- <cmd>` adds an ephemeral container. Use `-q` to hide the info line, or `--target=<container>` for the process namespace.

## Solution
```bash
k -n a10-triage describe pod p3 | tail     # 0/3 nodes: Insufficient cpu  -> resources
k -n a10-triage describe pod p2 | tail     # ErrImagePull, tag alpnie     -> image
k -n a10-triage logs p1                    # MODE is not set              -> config
```
```bash
k -n a10-triage get pod p1 -o yaml > p1.yaml    # add env: MODE from configMapKeyRef p1-cfg / key MODE
k -n a10-triage replace --force -f p1.yaml
k -n a10-triage set image pod/p2 web=nginx:1.27-alpine      # image is one of the few mutable Pod fields
# p3: delete it and re-create with requests.cpu: 100m (100 cores is impossible)
cat > {{COURSE}}/causes.txt <<'Y'
p1=config
p2=image
p3=resources
Y
k -n a10-triage debug ok --image=busybox:1.36 -i -q -- wget -qO- http://localhost > {{COURSE}}/debug.txt
```
