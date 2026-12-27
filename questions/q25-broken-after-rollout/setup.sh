source "$KP_ROOT/engine/lib.sh"
mkns q25-town
shop() { # name image release
  kapply <<Y
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $1
  namespace: q25-town
spec:
  replicas: 2
  selector:
    matchLabels: {app: $1}
  template:
    metadata:
      labels: {app: $1, release: $3}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: web
        image: $2
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet: {path: /, port: 80}
          periodSeconds: 2
Y
}
for s in bakery brewery butcher; do
  shop $s nginx:1.26-alpine v1
  kapply <<Y
apiVersion: v1
kind: Service
metadata:
  name: $s
  namespace: q25-town
spec:
  selector: {app: $s$([ $s = brewery ] && echo ", release: v1")}
  ports:
  - port: 80
Y
done
for s in bakery brewery butcher; do wait_deploy q25-town $s; done
for s in bakery brewery butcher; do shop $s nginx:1.27-alpine v2; done
for s in bakery brewery butcher; do wait_deploy q25-town $s; done
