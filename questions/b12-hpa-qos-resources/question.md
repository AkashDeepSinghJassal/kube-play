---
id: b12
title: HPA, resources and QoS classes
topics: autoscaling, resources, deployments
domains: deployment, config-security
difficulty: medium
weight: 6
minutes: 8
namespaces: b12-scale
source: https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/
---
## Task
Namespace `b12-scale` has Deployment `worker` (`nginx:1.27-alpine`, 2 replicas, no resources) and three standalone Pods `qos-1`, `qos-2`, `qos-3` (`busybox:1.36`, `sleep`). The cluster has no metrics server, so the autoscaler will not actually scale. Only the objects you create are checked.

1. Give the container of Deployment `worker` these resources: requests `cpu: 100m`, `memory: 64Mi`; limits `cpu: 200m`, `memory: 128Mi`. Wait for the rollout to finish.
2. Create a HorizontalPodAutoscaler named `worker` (API version `autoscaling/v2`) for Deployment `worker` with:
   - minReplicas `2`, maxReplicas `6`
   - metric cpu, average **utilization** `60`
   - metric memory, average **utilization** `70`
   - `behavior.scaleDown.stabilizationWindowSeconds: 120`

   Save the manifest as `{{COURSE}}/hpa.yaml` and apply it.
3. Pod `qos-1` currently has only requests. Recreate it (same name, image `busybox:1.36`, command `sleep 3600`) so that its QoS class is **Guaranteed**. Leave `qos-2` and `qos-3` unchanged.
4. Write the QoS class of the three Pods to `{{COURSE}}/qos.txt`, one line per Pod in the form `<pod name>=<class>` (for example `qos-3=BestEffort`), in the order qos-1, qos-2, qos-3.

## Hints
- `k set resources deploy worker --requests=... --limits=...`.
- `k autoscale` cannot set memory or behavior. Write the YAML, or generate a start with `k autoscale deploy worker --min=2 --max=6 --cpu-percent=60 --dry-run=client -o yaml`.
- Guaranteed means every container has requests equal to limits for both cpu and memory.
- `k get pod qos-1 -o jsonpath='{.status.qosClass}'`.

## Solution
```bash
k -n b12-scale set resources deploy worker --requests=cpu=100m,memory=64Mi --limits=cpu=200m,memory=128Mi
k -n b12-scale rollout status deploy worker
cat > {{COURSE}}/hpa.yaml <<'Y'
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: worker, namespace: b12-scale}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: worker}
  minReplicas: 2
  maxReplicas: 6
  metrics:
  - type: Resource
    resource: {name: cpu, target: {type: Utilization, averageUtilization: 60}}
  - type: Resource
    resource: {name: memory, target: {type: Utilization, averageUtilization: 70}}
  behavior:
    scaleDown: {stabilizationWindowSeconds: 120}
Y
k apply -f {{COURSE}}/hpa.yaml
k -n b12-scale delete pod qos-1 --wait=true
k -n b12-scale run qos-1 --image=busybox:1.36 --overrides='{"spec":{"containers":[{"name":"qos-1","image":"busybox:1.36","command":["sleep","3600"],"resources":{"requests":{"cpu":"50m","memory":"32Mi"},"limits":{"cpu":"50m","memory":"32Mi"}}}]}}'
cat > {{COURSE}}/qos.txt <<'Y'
qos-1=Guaranteed
qos-2=Burstable
qos-3=BestEffort
Y
```
