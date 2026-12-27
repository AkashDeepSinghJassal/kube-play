source "$KP_ROOT/engine/lib.sh"
mkns b10-tokens
kapply <<'Y'
apiVersion: v1
kind: ServiceAccount
metadata: {name: reader, namespace: b10-tokens}
---
apiVersion: v1
kind: Pod
metadata: {name: legacy, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  containers:
  - {name: app, image: "busybox:1.36", command: ["sleep", "1d"]}
Y
wait_pod b10-tokens legacy
