source "$KP_ROOT/engine/lib.sh"
mkns m08-tenant
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: probe
  namespace: m08-tenant
spec:
  containers:
  - name: probe
    image: busybox:1.36
    command: ["sleep", "3600"]
Y
wait_pod m08-tenant probe 90s
