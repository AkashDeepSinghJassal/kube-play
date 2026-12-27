---
id: q17
title: Get the theatre's programme to start
topics: initcontainers, multi-container, deployments, services, troubleshooting
difficulty: easy
weight: 5
minutes: 5
namespaces: q17-theatre
source: https://kubernetes.io/docs/concepts/workloads/pods/init-containers/
---
## Task
The theatre's Deployment `programme` in Namespace `q17-theatre` should show tonight's page, but its Pod never starts: it stays in `Init:0/1`. The manifest of the Deployment is in `{{COURSE}}/programme.yaml`.

1. The init container `wait` is waiting for something. Find out what it is and create it, offering port **80**, so that it leads to the Pods that should answer there. Do not remove or change `wait`.
2. Add a second init container `stamp` (image `busybox:1.36`) that runs **after** `wait`. It mounts the existing volume `pages` at `/pages` and runs this command in a shell: `echo "doors open at 19:30" > /pages/index.html`
3. Apply the change and wait for the rollout. The Service `programme` must return the text `doors open at 19:30`.

## Hints
- `k -n q17-theatre logs deploy/programme -c wait` shows what the init container is doing. Its command is in `programme.yaml`.
- It looks up a name in DNS. Which kind of object gives Pods a DNS name? Look at what else runs in the Namespace.
- It needs a Service `scripts` for the Pods of the Deployment `scripts`. See `k expose -h`.
- Init containers run one after the other, in the order of the list. A shell command is written as `["sh", "-c", "..."]`.

## Solution
```bash
k -n q17-theatre logs deploy/programme -c wait          # it cannot look up "scripts"
k -n q17-theatre get deploy,svc,pods --show-labels
k -n q17-theatre expose deploy scripts --port=80
```
In `programme.yaml`, add `stamp` to the list `initContainers`, below `wait`:
```yaml
      - name: stamp
        image: busybox:1.36
        command: ["sh", "-c", "echo \"doors open at 19:30\" > /pages/index.html"]
        volumeMounts:
        - name: pages
          mountPath: /pages
```
```bash
k apply -f {{COURSE}}/programme.yaml
k -n q17-theatre rollout status deploy programme
k -n q17-theatre run tmp --rm -i --restart=Never --image=nginx:1.27-alpine -- curl -s programme
```
