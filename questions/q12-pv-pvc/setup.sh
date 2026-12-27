source "$KP_ROOT/engine/lib.sh"
mkns q12-museum
kapply <<'Y'
apiVersion: v1
kind: PersistentVolume
metadata:
  name: q12-museum-pv
spec:
  capacity:
    storage: 500Mi
  accessModes: ["ReadWriteMany"]
  storageClassName: museum-disk
  hostPath:
    path: /mnt/museum
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: scans
  namespace: q12-museum
spec:
  accessModes: ["ReadWriteOnce"]
  storageClassName: museum
  resources:
    requests:
      storage: 300Mi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: gallery
  namespace: q12-museum
spec:
  replicas: 2
  selector:
    matchLabels: {app: gallery}
  template:
    metadata:
      labels: {app: gallery}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
Y
own pv/q12-museum-pv
wait_deploy q12-museum gallery
