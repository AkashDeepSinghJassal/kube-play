source "$KP_ROOT/engine/lib.sh"
N=b10-tokens
k -n $N patch sa reader -p '{"automountServiceAccountToken": false}'
k -n $N delete pod legacy --wait=true
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata: {name: legacy, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  containers:
  - {name: app, image: "busybox:1.36", command: ["sleep", "1d"]}
---
apiVersion: v1
kind: Pod
metadata: {name: p-off, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  containers:
  - {name: web, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: p-on, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  automountServiceAccountToken: true
  containers:
  - {name: web, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: p-proj, namespace: b10-tokens}
spec:
  serviceAccountName: reader
  automountServiceAccountToken: false
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "1d"]
    volumeMounts:
    - {name: vault-token, mountPath: /var/run/secrets/vault, readOnly: true}
  volumes:
  - name: vault-token
    projected:
      sources:
      - serviceAccountToken: {audience: vault, expirationSeconds: 3600, path: token}
Y
for p in legacy p-off p-on p-proj; do wait_pod $N $p; done
