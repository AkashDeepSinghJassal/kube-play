source "$KP_ROOT/engine/lib.sh"
mkns a09-legacy
course manifests/deploy.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: a09-legacy
spec:
  replicas: 2
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
      - name: api
        image: nginx:1.27-alpine
        resources:
          requests: {cpu: 20m, memory: 16Mi}
Y
course manifests/cronjob.yaml <<'Y'
apiVersion: batch/v1beta1
kind: CronJob
metadata:
  name: cleanup
  namespace: a09-legacy
spec:
  schedule: "*/10 * * * *"
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: cleanup
            image: busybox:1.36
            command: ["sh", "-c", "echo cleanup"]
Y
course manifests/hpa.yaml <<'Y'
apiVersion: autoscaling/v2beta2
kind: HorizontalPodAutoscaler
metadata:
  name: api
  namespace: a09-legacy
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api
  minReplicas: 2
  maxReplicas: 4
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 80
Y
course manifests/pdb.yaml <<'Y'
apiVersion: policy/v1beta1
kind: PodDisruptionBudget
metadata:
  name: api
  namespace: a09-legacy
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app: api
Y
