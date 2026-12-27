source "$KP_ROOT/engine/lib.sh"
mkns b07-fleet
for spec in "red 2 nginx:1.27-alpine" "blue 2 nginx:1.26-alpine" "green 1 httpd:2.4-alpine"; do
  set -- $spec
  k -n b07-fleet create deploy "$1" --image="$3" --replicas="$2" --dry-run=client -o yaml | kapply
  wait_deploy b07-fleet "$1"
  sleep 1
done
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: stuck
  namespace: b07-fleet
spec:
  containers:
  - name: stuck
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources:
      requests:
        cpu: "100"
Y
