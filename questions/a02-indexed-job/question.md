---
id: a02
title: Indexed Job with a pod failure policy
topics: jobs, yaml-authoring
difficulty: hard
weight: 7
minutes: 9
namespaces: a02-batch
source: https://kubernetes.io/docs/concepts/workloads/controllers/job/
---
## Task
In Namespace `a02-batch` create a Job named `shard` and save its manifest as `{{COURSE}}/shard.yaml` (apply that file).

- image `busybox:1.36`, container name `main`
- every Pod prints exactly one line `shard <index>`, where `<index>` is the Pod's completion index (for example `shard 3`). Use the shell command `echo "shard $JOB_COMPLETION_INDEX"` (run it with `sh -c`; Kubernetes sets that variable in Indexed Jobs)
- the Job must complete **5** times, with at most **2** Pods running at the same time, and every completion must have its own stable index (Indexed completion mode)
- Pod restart policy `Never`, at most **2** retries (backoff limit)
- the Job fails as a whole after **120** seconds, whatever happens
- finished Pods and the Job are removed automatically **600** seconds after the Job finishes
- if the container ever exits with code **42**, the whole Job must fail immediately, without further retries (pod failure policy)

When the Job has completed, collect the logs of all its Pods and write them, **sorted alphabetically**, to `{{COURSE}}/out.txt` (5 lines). To sort, pipe the `kubectl logs` output through `| sort`.

## Hints
- `k create job -h` helps for the skeleton; most fields need YAML: `completionMode`, `completions`, `parallelism`, `backoffLimit`, `activeDeadlineSeconds`, `ttlSecondsAfterFinished`, `podFailurePolicy`.
- The index is available as env var `JOB_COMPLETION_INDEX` inside each Pod of an Indexed Job.
- `podFailurePolicy.rules[]` needs `action: FailJob` and `onExitCodes` with `containerName`, `operator: In`, `values: [42]`. It requires `restartPolicy: Never`.
- All Pods share the label `job-name=shard`: `k logs -l job-name=shard`.

## Solution
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: shard
  namespace: a02-batch
spec:
  completionMode: Indexed
  completions: 5
  parallelism: 2
  backoffLimit: 2
  activeDeadlineSeconds: 120
  ttlSecondsAfterFinished: 600
  podFailurePolicy:
    rules:
    - action: FailJob
      onExitCodes:
        containerName: main
        operator: In
        values: [42]
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c", "echo shard $JOB_COMPLETION_INDEX"]
```
```bash
k apply -f {{COURSE}}/shard.yaml
k -n a02-batch wait job/shard --for=condition=complete --timeout=90s
k -n a02-batch logs -l job-name=shard --tail=-1 | sort > {{COURSE}}/out.txt
```
