source "$KP_ROOT/engine/lib.sh"
mkns q13-darkroom
kapply <<'Y'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: negatives
  namespace: q13-darkroom
spec:
  storageClassName: q13-ondemand
  accessModes: ["ReadWriteOnce"]
  resources:
    requests:
      storage: 4Gi
Y
