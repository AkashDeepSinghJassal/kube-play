source "$KP_ROOT/engine/lib.sh"
mkns q16-stadium
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: turnstiles
  namespace: q16-stadium
spec:
  replicas: 1
  selector:
    matchLabels:
      app: turnstiles
  template:
    metadata:
      labels:
        app: turnstiles
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: counter
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          n=0
          while true; do
            n=$((n + 1))
            echo "gate $((10 + n % 9)): $((n * 7 % 40)) visitors" >> /data/gates.log
            [ "$n" = 5 ] && echo "gate 27: JAMMED, visitors are waiting" >> /data/gates.log
            sleep 2
          done
        volumeMounts:
        - name: data
          mountPath: /data
      - name: gate-log
        image: busybox:1.36
        command: ["sh", "-c", "tail -n+1 -F /data/gate.log"]
        volumeMounts:
        - name: cache
          mountPath: /data
      volumes:
      - name: data
        emptyDir: {}
      - name: cache
        emptyDir: {}
Y
wait_deploy q16-stadium turnstiles
