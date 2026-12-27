source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-canary
  namespace: a06-shop
spec:
  replicas: 1
  selector:
    matchLabels: {app: shop, track: canary}
  template:
    metadata:
      labels: {app: shop, track: canary}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
Y
wait_deploy a06-shop shop-canary
for i in $(seq 1 20); do
  n=$(k -n a06-shop get endpointslices -l kubernetes.io/service-name=shop -o jsonpath='{.items[*].endpoints[*].addresses[0]}' | wc -w)
  [ "$n" -ge 5 ] && break; sleep 1
done
s=$(k -n a06-shop get pods -l app=shop,track=stable --no-headers | wc -l | tr -d " ")
cn=$(k -n a06-shop get pods -l app=shop,track=canary --no-headers | wc -l | tr -d " ")
printf 'stable=%s\ncanary=%s\n' "$s" "$cn" > "$COURSE_DIR/split.txt"
