source "$KP_ROOT/engine/lib.sh"
mkns q08-cinema
rel() { # image screens price change-cause
  kapply <<Y
apiVersion: apps/v1
kind: Deployment
metadata:
  name: tickets
  namespace: q08-cinema
  annotations:
    kubernetes.io/change-cause: "$4"
spec:
  replicas: 3
  selector:
    matchLabels: {app: tickets}
  template:
    metadata:
      labels: {app: tickets}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: tickets
        image: $1
        env:
        - {name: SCREENS, value: "$2"}
        - {name: PRICE, value: "$3"}
Y
  wait_deploy q08-cinema tickets
}
rel nginx:1.26-alpine 4 8 "spring programme"
rel nginx:1.26-alpine 6 9 "summer programme"
rel nginx:1.26-alpine 8 9 "autumn programme"
rel nginx:1.27-alpine 8 10 "winter programme"
rel nginx:1.27-alpine 10 11 "holiday programme"
