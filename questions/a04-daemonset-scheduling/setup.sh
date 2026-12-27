source "$KP_ROOT/engine/lib.sh"
mkns a04-sched
k label node --all disk- >/dev/null 2>&1 || true
kapply <<'Y'
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-agent
  namespace: a04-sched
spec:
  selector:
    matchLabels: {app: node-agent}
  template:
    metadata:
      labels: {app: node-agent}
    spec:
      containers:
      - name: agent
        image: busybox:1.36
        command: ["sh", "-c", "while true; do echo agent on $(hostname); sleep 30; done"]
        resources:
          requests: {cpu: 10m, memory: 8Mi}
Y
k -n a04-sched rollout status ds/node-agent --timeout=90s
