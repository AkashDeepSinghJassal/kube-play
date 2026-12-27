source "$KP_ROOT/engine/lib.sh"
mkns q10-cafe
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: menu
  namespace: q10-cafe
  labels: {app: menu}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: nginx
    image: nginx:1.27-alpine
    command:
    - sh
    - -c
    - |
      mkdir -p /srv/specials
      echo 'Soup of the day: pumpkin' > /srv/specials/index.html
      echo 'Coffee and tea' > /usr/share/nginx/html/drinks.html
      echo 'server { listen 8080; root /srv/specials; }' > /etc/nginx/conf.d/specials.conf
      exec nginx -g 'daemon off;'
    ports:
    - containerPort: 80
    - containerPort: 8080
---
apiVersion: v1
kind: Service
metadata:
  name: menu
  namespace: q10-cafe
spec:
  selector: {app: menu}
  ports:
  - port: 80
    targetPort: 80
Y
wait_pod q10-cafe menu
for i in $(seq 1 20); do
  k -n q10-cafe exec menu -- wget -q -O /dev/null http://127.0.0.1:8080/ >/dev/null 2>&1 && break; sleep 1
done
# the visitors
for p in / /drinks.html /brunch.html / /brunch.html /drinks.html /brunch.html; do
  k -n q10-cafe exec menu -- wget -q -O /dev/null "http://127.0.0.1$p" >/dev/null 2>&1 || true
done
