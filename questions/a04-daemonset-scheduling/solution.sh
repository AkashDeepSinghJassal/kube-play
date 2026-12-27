source "$KP_ROOT/engine/lib.sh"
k -n a04-sched patch ds node-agent --type=json -p '[{"op":"add","path":"/spec/template/spec/tolerations","value":[{"key":"node-role.kubernetes.io/control-plane","operator":"Exists","effect":"NoSchedule"}]}]'
W=$(k get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
k label node "$W" disk=ssd
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata: {name: pinned, namespace: a04-sched}
spec:
  replicas: 2
  selector: {matchLabels: {app: pinned}}
  template:
    metadata: {labels: {app: pinned}}
    spec:
      nodeSelector: {disk: ssd}
      containers:
      - {name: nginx, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: affine, namespace: a04-sched, labels: {app: affine}}
spec:
  affinity:
    podAntiAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
      - topologyKey: kubernetes.io/hostname
        labelSelector: {matchLabels: {app: pinned}}
  containers:
  - {name: nginx, image: "nginx:1.27-alpine"}
Y
k -n a04-sched rollout status ds/node-agent --timeout=90s
wait_deploy a04-sched pinned 90s
wait_pod a04-sched affine 90s
