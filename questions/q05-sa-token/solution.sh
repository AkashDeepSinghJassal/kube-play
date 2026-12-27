source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: v1
kind: Secret
metadata:
  name: sensor-feed-token
  namespace: q05-weather
  annotations: {kubernetes.io/service-account.name: sensor-feed}
type: kubernetes.io/service-account-token
---
apiVersion: v1
kind: Pod
metadata:
  name: relay-station
  namespace: q05-weather
spec:
  serviceAccountName: sensor-feed
  automountServiceAccountToken: false
  containers:
  - name: relay-station
    image: busybox:1.36
    command: ["sleep", "1d"]
Y
for i in $(seq 1 20); do [ -n "$(k -n q05-weather get secret sensor-feed-token -o jsonpath='{.data.token}')" ] && break; sleep 0.5; done
k -n q05-weather get secret sensor-feed-token -o jsonpath='{.data.token}' | base64 -d > "$COURSE_DIR/sensor.token"
wait_pod q05-weather relay-station
