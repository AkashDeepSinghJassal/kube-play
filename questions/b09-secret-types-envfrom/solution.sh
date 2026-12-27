source "$KP_ROOT/engine/lib.sh"
k -n b09-secrets create secret tls web-tls --cert="$COURSE_DIR/tls.crt" --key="$COURSE_DIR/tls.key"
k -n b09-secrets create secret docker-registry regcred --docker-server=registry.example.test \
  --docker-username=ci --docker-password=s3cret --docker-email=ci@example.test
k -n b09-secrets create secret generic db --from-literal=user=admin --from-literal=pass=hunter2
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata: {name: app, namespace: b09-secrets}
spec:
  imagePullSecrets: [{name: regcred}]
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "3600"]
    envFrom:
    - prefix: DB_
      secretRef: {name: db}
    volumeMounts:
    - {name: tls, mountPath: /tls, readOnly: true}
  volumes:
  - name: tls
    secret: {secretName: web-tls, defaultMode: 0400}
Y
wait_pod b09-secrets app 120s
k -n b09-secrets exec app -- printenv DB_pass > "$COURSE_DIR/pass.txt"
