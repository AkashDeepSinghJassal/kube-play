---
id: b03
title: Tune a rolling update
topics: deployments, rollouts
domains: deployment
difficulty: medium
weight: 6
minutes: 8
namespaces: b03-rollout
source: https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#updating-a-deployment
---
## Task
Deployment `api` (4 replicas, image `nginx:1.26-alpine`) runs in Namespace `b03-rollout` with the default update settings and a single revision.

Roll out a tuned version of it so that **only one new revision** (revision 2) is created:

1. Configure the Deployment with the `RollingUpdate` strategy, `maxSurge: 1`, `maxUnavailable: 0`, `minReadySeconds: 5` and `revisionHistoryLimit: 3`.
2. **Pause** the rollout of the Deployment.
3. While it is paused, change the container image to `nginx:1.27-alpine` **and** set a CPU request of `20m` on the container.
4. **Resume** the rollout and wait until it is complete (4 ready replicas on the new image).
5. Record the change cause `tuned-rollout` as the annotation `kubernetes.io/change-cause` on the Deployment.
6. Save the output of `kubectl rollout history` for the Deployment to `{{COURSE}}/history.txt`.

## Hints
- `kubectl rollout pause|resume deploy/api`. Changes made while paused are batched into one new ReplicaSet when you resume.
- `kubectl set image` and `kubectl set resources` each change the Pod template; do them while paused.
- `kubectl patch` or `kubectl edit` can set the strategy fields and `minReadySeconds`.
- `kubectl annotate deploy api kubernetes.io/change-cause=...`

## Solution
```bash
kubectl -n b03-rollout patch deploy api --type merge -p '{"spec":{"minReadySeconds":5,"revisionHistoryLimit":3,"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":1,"maxUnavailable":0}}}}'
kubectl -n b03-rollout rollout pause deploy/api
kubectl -n b03-rollout set image deploy/api api=nginx:1.27-alpine
kubectl -n b03-rollout set resources deploy/api --requests=cpu=20m
kubectl -n b03-rollout rollout resume deploy/api
kubectl -n b03-rollout rollout status deploy/api
kubectl -n b03-rollout annotate deploy/api kubernetes.io/change-cause=tuned-rollout
kubectl -n b03-rollout rollout history deploy/api > {{COURSE}}/history.txt
```
