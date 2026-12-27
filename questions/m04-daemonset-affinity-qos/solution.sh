source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: apps/v1
kind: DaemonSet
metadata: {name: collector, namespace: m04-nodes}
spec:
  selector: {matchLabels: {app: collector}}
  template:
    metadata: {labels: {app: collector}}
    spec:
      tolerations:
      - {key: node-role.kubernetes.io/control-plane, operator: Exists, effect: NoSchedule}
      containers:
      - {name: c, image: "busybox:1.36", command: ["sleep", "3600"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: cache, namespace: m04-nodes}
spec:
  replicas: 2
  selector: {matchLabels: {app: cache}}
  template:
    metadata: {labels: {app: cache}}
    spec:
      nodeSelector: {m04-role: cache}
      containers:
      - name: c
        image: nginx:1.27-alpine
        resources:
          requests: {cpu: 100m, memory: 64Mi}
          limits: {cpu: 100m, memory: 64Mi}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: front, namespace: m04-nodes}
spec:
  replicas: 2
  selector: {matchLabels: {app: front}}
  template:
    metadata: {labels: {app: front}}
    spec:
      affinity:
        podAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - topologyKey: kubernetes.io/hostname
            labelSelector: {matchLabels: {app: cache}}
      containers:
      - {name: c, image: "nginx:1.27-alpine"}
Y
k -n m04-nodes rollout status ds/collector --timeout=120s
wait_deploy m04-nodes cache 120s
wait_deploy m04-nodes front 120s
k -n m04-nodes get pod -l app=cache -o jsonpath='{.items[0].status.qosClass}' > "$COURSE_DIR/qos.txt"
