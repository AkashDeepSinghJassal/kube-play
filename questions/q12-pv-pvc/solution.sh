source "$KP_ROOT/engine/lib.sh"
k -n q12-museum delete pvc scans
kapply <<'Y'
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: scans, namespace: q12-museum}
spec:
  accessModes: ["ReadWriteMany"]
  storageClassName: museum-disk
  resources: {requests: {storage: 300Mi}}
Y
k -n q12-museum patch deploy gallery -p '
spec:
  template:
    spec:
      containers:
      - name: nginx
        volumeMounts: [{name: scans, mountPath: /usr/share/nginx/html/scans, readOnly: true}]
      volumes: [{name: scans, persistentVolumeClaim: {claimName: scans}}]
'
wait_deploy q12-museum gallery
