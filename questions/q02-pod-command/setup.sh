source "$KP_ROOT/engine/lib.sh"
mkns q02-parcel
pod() { # name app hall image
  kapply <<Y
apiVersion: v1
kind: Pod
metadata:
  name: $1
  namespace: q02-parcel
  labels: {app: $2, hall: $3}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: $2
    image: $4
Y
}
pod scanner-1 scanner west  nginx:1.27-alpine
pod scanner-2 scanner north nginx:1.27-alpine
pod scanner-3 scanner west  nginx:1.26-alpine
pod scanner-4 scanner south nginx:1.27-alpine
pod door-1    door    west  nginx:1.27-alpine
for p in scanner-1 scanner-2 scanner-3 scanner-4 door-1; do wait_pod q02-parcel "$p"; done
