---
id: m03
title: Archive CronJob with a quota-limited PVC
topics: cronjobs, pv-pvc, securitycontext, quotas
domains: design-build, config-security
mixed: true
difficulty: hard
weight: 11
minutes: 14
namespaces: m03-batch
source: https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/
---
## Task
Namespace `m03-batch` has a ResourceQuota `cap` (1 PersistentVolumeClaim, 200Mi requested storage, 6 Pods). Do not change it. The cluster default StorageClass `standard` provisions volumes on demand.

1. Create PersistentVolumeClaim `archive`: 100Mi, ReadWriteOnce, StorageClass `standard`.
2. Create CronJob `snap` with schedule `*/1 * * * *`, `successfulJobsHistoryLimit: 2`, one container (image `busybox:1.36`) that runs `sh -c "date >> /out/log"`, with volume `archive` (the PVC) mounted at `/out`. The Pod must run as user `1000`, with `fsGroup: 2000`, and `runAsNonRoot: true`.
3. Do not wait for the schedule. Trigger a Job named `snap-now` from the CronJob and make sure it completes.
4. Write a PVC manifest for a second claim `extra` in Namespace `m03-batch` (50Mi, ReadWriteOnce, StorageClass `standard`) to `{{COURSE}}/extra-pvc.yaml` and try to apply it. The quota must reject it. Save the error message printed by `kubectl` to `{{COURSE}}/quota.txt`. Claim `extra` must not exist afterwards.
5. Create Pod `reader` (image `busybox:1.36`, command `sleep 1d`) that mounts PVC `archive` at `/out`. Save the output of `cat /out/log`, run **inside** `reader`, to `{{COURSE}}/log.txt`.

The file `/out/log` must be owned by user 1000.

## Hints
- The `standard` class binds volumes only when a Pod uses the claim (WaitForFirstConsumer), so the PVC stays `Pending` until the Job or `reader` runs.
- `kubectl create job NAME --from=cronjob/snap`.
- `runAsNonRoot` needs a numeric user, either from `runAsUser` or from the image.
- Quota errors appear on stderr: `kubectl apply -f ... 2> {{COURSE}}/quota.txt`.
- `kubectl describe resourcequota cap` shows what is used.

## Solution
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: archive, namespace: m03-batch}
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources: {requests: {storage: 100Mi}}
---
apiVersion: batch/v1
kind: CronJob
metadata: {name: snap, namespace: m03-batch}
spec:
  schedule: "*/1 * * * *"
  successfulJobsHistoryLimit: 2
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: Never
          securityContext: {runAsUser: 1000, fsGroup: 2000, runAsNonRoot: true}
          containers:
          - name: snap
            image: busybox:1.36
            command: ["sh", "-c", "date >> /out/log"]
            volumeMounts: [{name: archive, mountPath: /out}]
          volumes:
          - name: archive
            persistentVolumeClaim: {claimName: archive}
```
```bash
kubectl -n m03-batch create job snap-now --from=cronjob/snap
kubectl apply -f {{COURSE}}/extra-pvc.yaml 2> {{COURSE}}/quota.txt   # exceeded quota: cap ... persistentvolumeclaims
# Pod reader: busybox:1.36, sleep 1d, PVC archive at /out
kubectl -n m03-batch exec reader -- cat /out/log > {{COURSE}}/log.txt
```
