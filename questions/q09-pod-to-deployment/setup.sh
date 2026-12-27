source "$KP_ROOT/engine/lib.sh"
mkns q09-warehouse
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: label-printer-old
  namespace: q09-warehouse
  labels:
    app: label-printer-old
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: printer
    image: busybox:1.36
    command: ["sh", "-c", "while true; do date | tee -a /queue/labels; sleep 5; done"]
    env:
    - name: PAPER
      value: a6
    resources:
      requests:
        cpu: 20m
    volumeMounts:
    - name: queue
      mountPath: /queue
  volumes:
  - name: queue
    emptyDir: {}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: label-printer
  namespace: q09-warehouse
  labels:
    app: label-printer
spec:
  replicas: 1
  selector:
    matchLabels:
      app: label-printer
  template:
    metadata:
      labels:
        app: label-printer
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: printer
        image: busybox:1.36
        command: ["sh", "-c", "while true; do date | tee -a /queue/labels; sleep 5; done"]
        resources:
          requests:
            cpu: 20m
Y
wait_pod q09-warehouse label-printer-old
wait_deploy q09-warehouse label-printer
