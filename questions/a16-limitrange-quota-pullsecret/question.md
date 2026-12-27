---
id: a16
title: LimitRange, ResourceQuota and an image pull secret
topics: limitranges, quotas, resources, secrets, serviceaccounts
difficulty: hard
weight: 8
minutes: 9
namespaces: a16-quota
source: inspired by https://kubernetes.io/docs/concepts/policy/limit-range/ and https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/
---
## Task
Namespace `a16-quota` already runs Deployment `hungry` (1 replica, `nginx:1.27-alpine`, no resource settings). The platform team now wants the namespace capped.

1. Create a **LimitRange** `defaults` in `a16-quota` so every container without its own settings gets:
   requests `cpu: 50m`, `memory: 32Mi`; limits `cpu: 100m`, `memory: 64Mi`.
2. Create a **ResourceQuota** `cap` in `a16-quota` allowing at most: `4` pods, `requests.cpu: 400m`, `requests.memory: 256Mi`, `limits.cpu: 800m`, `limits.memory: 512Mi`.
3. Scale Deployment `hungry` to **3** replicas. All 3 pods must be Running and Ready, and **every** pod (including the one that existed before) must carry the default requests and limits from the LimitRange.
4. Create a docker-registry Secret `regcred` in `a16-quota` for server `registry.example.com`, username `deploy`, password `S3cr3t-pull`, email `deploy@example.com`.
5. Make ServiceAccount `default` in `a16-quota` use `regcred` as an image pull secret, so pods created from now on pull with it automatically (do not edit the Deployment for this).

## Hints
- A LimitRange only affects objects created after it exists. Existing Pods keep what they had.
- `k create quota cap --hard=...` and `k create secret docker-registry regcred --docker-server=... --docker-username=...` work imperatively; a LimitRange needs YAML (`type: Container`, `default`, `defaultRequest`).
- Pods created before the LimitRange have no requests. A rollout (`k rollout restart`) recreates them.
- `k patch sa default -p '{"imagePullSecrets":[{"name":"regcred"}]}'`
- `k describe quota cap` shows used versus hard.

## Solution
```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: defaults
  namespace: a16-quota
spec:
  limits:
  - type: Container
    defaultRequest: {cpu: 50m, memory: 32Mi}
    default: {cpu: 100m, memory: 64Mi}
```
```bash
k -n a16-quota create quota cap --hard=pods=4,requests.cpu=400m,requests.memory=256Mi,limits.cpu=800m,limits.memory=512Mi
k -n a16-quota scale deploy hungry --replicas=3
k -n a16-quota rollout restart deploy hungry     # old pod had no defaults
k -n a16-quota rollout status deploy hungry
k -n a16-quota create secret docker-registry regcred --docker-server=registry.example.com \
  --docker-username=deploy --docker-password='S3cr3t-pull' --docker-email=deploy@example.com
k -n a16-quota patch sa default -p '{"imagePullSecrets":[{"name":"regcred"}]}'
```
