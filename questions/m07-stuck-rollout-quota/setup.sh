source "$KP_ROOT/engine/lib.sh"
mkns m07-release
rm -f "$COURSE_DIR"/events.txt "$COURSE_DIR"/history.txt

kapply <<'Y'
apiVersion: v1
kind: ResourceQuota
metadata: {name: cap, namespace: m07-release}
spec:
  hard:
    requests.cpu: 500m
    pods: "8"
---
apiVersion: v1
kind: Service
metadata: {name: billing, namespace: m07-release}
spec:
  selector: {app: billing}
  ports: [{port: 80, targetPort: 80}]
Y

mk() { # image cpu change-cause
  cat <<Y
apiVersion: apps/v1
kind: Deployment
metadata:
  name: billing
  namespace: m07-release
  annotations:
    kubernetes.io/change-cause: "$3"
spec:
  replicas: 3
  selector:
    matchLabels: {app: billing}
  template:
    metadata:
      labels: {app: billing}
    spec:
      containers:
      - name: billing
        image: $1
        ports: [{containerPort: 80}]
        resources:
          requests: {cpu: $2}
Y
}

# revision 1: healthy, 3 x 100m = 300m of the 500m quota
mk nginx:1.26-alpine 100m "initial release" | kapply
wait_deploy m07-release billing
# revision 2: 300m per Pod; a surge Pod would need 300m + 300m = 600m > 500m, so the rollout stalls
mk nginx:1.27-alpine 300m "upgrade to 1.27-alpine" | kapply
sleep 12
k -n m07-release get rs
