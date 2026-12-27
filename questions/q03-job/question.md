---
id: q03
title: Repair the photo resize Job
topics: jobs, yaml-authoring
difficulty: medium
weight: 6
minutes: 6
namespaces: q03-photos
source: https://kubernetes.io/docs/concepts/workloads/controllers/job/
---
## Task
A photo studio resizes its holiday pictures in batches. A colleague started a Job manifest at `{{COURSE}}/resize.yaml`, but it does not work yet.

Repair the file, so that the Job `resize-photos` in Namespace `q03-photos` works with its container `resizer` (image `busybox:1.36`). Each Pod must print `resized` and then wait for 2 seconds (`sleep 2`).

The studio also wants this:

- the work consists of **6** successful Pods
- up to **3** Pods may run at the same time
- Kubernetes must stop the whole Job if it is still running after **90** seconds
- Kubernetes may retry failed Pods at most **1** time (the backoff limit of the Job)

Keep your changes in `{{COURSE}}/resize.yaml`, create the Job from it and wait until it is complete. Then write the name of any one Pod of this Job that succeeded to `{{COURSE}}/done-pod.txt`.

## Hints
- Try `k apply -f {{COURSE}}/resize.yaml` and read the error. After that, `k -n q03-photos describe pod` shows why the Pods fail.
- The Pod template of an existing Job cannot be changed. Delete the Job before you apply the file again.
- `k explain job.spec` lists the fields for the number of Pods, the parallel Pods, the time limit and the retries.
- A Job does not accept every `restartPolicy`. And `&&` is something only a shell understands.
- The command needs the form `["sh", "-c", "..."]`. `k -n q03-photos get pods` shows the Pods of the Job.

## Solution
The API server refuses `restartPolicy: Always` in a Job. The command also needs a shell, because without one the whole text is taken as the name of a program.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: resize-photos
  namespace: q03-photos
spec:
  completions: 6
  parallelism: 3
  activeDeadlineSeconds: 90
  backoffLimit: 1
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: resizer
        image: busybox:1.36
        command: ["sh", "-c", "echo resized && sleep 2"]
```
```bash
k apply -f {{COURSE}}/resize.yaml
k -n q03-photos wait job/resize-photos --for=condition=Complete --timeout=90s
k -n q03-photos get pods -l job-name=resize-photos     # pick one with STATUS Completed
echo <pod-name> > {{COURSE}}/done-pod.txt
```
