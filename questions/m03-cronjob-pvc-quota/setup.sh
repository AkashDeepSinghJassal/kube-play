source "$KP_ROOT/engine/lib.sh"
mkns m03-batch
rm -f "$COURSE_DIR"/extra-pvc.yaml "$COURSE_DIR"/quota.txt "$COURSE_DIR"/log.txt
kapply <<'Y'
apiVersion: v1
kind: ResourceQuota
metadata: {name: cap, namespace: m03-batch}
spec:
  hard:
    persistentvolumeclaims: "1"
    requests.storage: 200Mi
    pods: "6"
Y
