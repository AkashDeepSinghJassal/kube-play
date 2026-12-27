source "$KP_ROOT/engine/lib.sh"
N="-n m06-orders"
k $N patch svc db --type merge -p '{"spec":{"selector":{"app":"db"}}}'
k $N patch deploy db --type json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
wait_deploy m06-orders db
k $N patch deploy orders --type strategic -p '
spec:
  template:
    spec:
      initContainers:
      - name: tail
        image: busybox:1.36
        restartPolicy: Always
        command: ["sh", "-c", "tail -n+1 -F /var/log/nginx/access.log"]
        volumeMounts:
        - name: logs
          mountPath: /var/log/nginx
      containers:
      - name: web
        volumeMounts:
        - name: logs
          mountPath: /var/log/nginx
      volumes:
      - name: logs
        emptyDir: {}
'
wait_deploy m06-orders orders
POD=$(k $N get pod -l app=orders -o jsonpath='{.items[?(@.status.phase=="Running")].metadata.name}' | awk '{print $1}')
k $N logs "$POD" -c wait-db > "$COURSE_DIR/init.txt"
k $N get endpointslices -l kubernetes.io/service-name=db -o jsonpath='{.items[0].endpoints[0].addresses[0]}' > "$COURSE_DIR/ep.txt"
