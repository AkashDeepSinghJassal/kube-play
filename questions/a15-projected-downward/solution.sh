source "$KP_ROOT/engine/lib.sh"
k -n a15-proj create cm app-cfg --from-literal=LOG_LEVEL=debug --from-file=banner.txt="$COURSE_DIR/banner.txt"
k -n a15-proj create secret generic db-cred --from-literal=username=app --from-literal=password=S3cr3t-pw
k -n a15-proj get secret db-cred -o jsonpath='{.data.password}' | base64 -d > "$COURSE_DIR/password.txt"
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: viewer
  namespace: a15-proj
  labels:
    app: viewer
    tier: ui
spec:
  containers:
  - name: viewer
    image: busybox:1.36
    command: ["sleep", "1d"]
    env:
    - name: LOG_LEVEL
      valueFrom:
        configMapKeyRef:
          name: app-cfg
          key: LOG_LEVEL
    - name: POD_IP
      valueFrom:
        fieldRef:
          fieldPath: status.podIP
    - name: NODE
      valueFrom:
        fieldRef:
          fieldPath: spec.nodeName
    volumeMounts:
    - name: bundle
      mountPath: /etc/bundle
      readOnly: true
  volumes:
  - name: bundle
    projected:
      sources:
      - configMap:
          name: app-cfg
          items:
          - key: banner.txt
            path: banner.txt
      - secret:
          name: db-cred
          items:
          - key: password
            path: creds/password
            mode: 0400
      - downwardAPI:
          items:
          - path: labels
            fieldRef:
              fieldPath: metadata.labels
Y
wait_pod a15-proj viewer 90s
