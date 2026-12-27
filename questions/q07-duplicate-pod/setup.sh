source "$KP_ROOT/engine/lib.sh"
mkns q07-depot q07-harbour
k label ns q07-depot region=south --overwrite
k label ns q07-harbour region=north --overwrite
i=0
for r in depot:alpine:diesel depot:atlantic:electric depot:baltic:electric depot:balkan:diesel \
         harbour:adriatic:diesel harbour:baltic:electric harbour:aegean:diesel; do
  i=$((i+1))
  IFS=: read -r team route engine <<<"$r"
  kapply <<Y
apiVersion: v1
kind: Pod
metadata:
  name: courier-$i
  namespace: q07-$team
  labels: {app: courier, engine: $engine}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: courier
    image: nginx:1.27-alpine
    env:
    - {name: ROUTE, value: $route}
    - {name: SHIFT, value: "$i"}
Y
done
k -n q07-depot wait pod --all --for=condition=Ready --timeout=120s
k -n q07-harbour wait pod --all --for=condition=Ready --timeout=120s
