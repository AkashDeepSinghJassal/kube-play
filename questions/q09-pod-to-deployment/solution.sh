source "$KP_ROOT/engine/lib.sh"
k -n q09-warehouse patch deploy label-printer -p '
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: printer
        env: [{name: PAPER, value: a6}]
        securityContext:
          runAsUser: 1500
          runAsNonRoot: true
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
        volumeMounts: [{name: queue, mountPath: /queue}]
      volumes: [{name: queue, emptyDir: {}}]
'
wait_deploy q09-warehouse label-printer
k -n q09-warehouse delete pod label-printer-old --now
