source "$KP_ROOT/engine/lib.sh"
N=b12-scale
k -n $N set resources deploy worker --requests=cpu=100m,memory=64Mi --limits=cpu=200m,memory=128Mi
course hpa.yaml <<'Y'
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
k apply -f "$COURSE_DIR/hpa.yaml"
k -n $N delete pod qos-1 --wait=true
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: qos-1
  namespace: b12-scale
spec:
  containers:
  - name: qos-1
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources:
      requests: {cpu: 50m, memory: 32Mi}
      limits: {cpu: 50m, memory: 32Mi}
Y
cat > "$COURSE_DIR/qos.txt" <<'Y'
qos-1=Guaranteed
qos-2=Burstable
qos-3=BestEffort
Y
wait_deploy $N worker
k -n $N wait pod/qos-1 --for=condition=Ready --timeout=60s
