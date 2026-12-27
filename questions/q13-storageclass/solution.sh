source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata: {name: q13-ondemand}
provisioner: rancher.io/local-path
volumeBindingMode: WaitForFirstConsumer
reclaimPolicy: Retain
allowVolumeExpansion: true
---
apiVersion: v1
kind: Pod
metadata: {name: lab, namespace: q13-darkroom}
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: lab
    image: busybox:1.36
    command: ["sleep", "1d"]
    volumeMounts: [{name: film, mountPath: /film}]
  volumes: [{name: film, persistentVolumeClaim: {claimName: negatives}}]
Y
wait_pod q13-darkroom lab
k -n q13-darkroom get pvc negatives -o jsonpath='{.spec.volumeName}' > "$COURSE_DIR/volume-name.txt"
