source "$KP_ROOT/engine/lib.sh"
mkns q22-fleet
for p in v1:van v2:van t1:truck b1:bike c1:car b2:bike c2:car; do
  name="${p#*:}-${p%:*}"
  kapply <<Y
apiVersion: v1
kind: Pod
metadata:
  name: $name
  namespace: q22-fleet
  labels:
    vehicle: ${p#*:}
    status: waiting
  annotations:
    note: book inspection
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: vehicle
    image: busybox:1.36
    command: ["sleep", "1d"]
Y
done
k -n q22-fleet wait pod --all --for=condition=Ready --timeout=120s
