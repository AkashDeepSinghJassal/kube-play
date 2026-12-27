source "$KP_ROOT/engine/lib.sh"
mkns b06-debug
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: web
  namespace: b06-debug
spec:
  containers:
  - name: web
    image: nginx:1.27-alpine
    ports: [{containerPort: 80}]
---
apiVersion: v1
kind: Pod
metadata:
  name: crashy
  namespace: b06-debug
spec:
  containers:
  - name: crashy
    image: busybox:1.36
    command: ["sh", "-c", "echo boot; exit 1"]
---
apiVersion: v1
kind: Pod
metadata:
  name: badimg
  namespace: b06-debug
spec:
  containers:
  - name: badimg
    image: nginx:1.99-alpine
Y
wait_pod b06-debug web 90s
# let the pull failure show up in the events
for i in $(seq 1 30); do
  k -n b06-debug get events --field-selector involvedObject.name=badimg -o name 2>/dev/null | grep -q . && break
  sleep 2
done
