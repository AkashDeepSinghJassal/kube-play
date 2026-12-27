---
id: a01
title: CronJob with concurrency control and a manual run
topics: cronjobs, jobs
difficulty: medium
weight: 6
minutes: 7
namespaces: a01-reports
source: https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/
---
## Task
Namespace `a01-reports` already contains a CronJob `old-report`. Do all of the following:

1. Create a CronJob `report` in `a01-reports` with these properties:
   - runs every 2 minutes
   - image `busybox:1.36`, shell command `date; sleep 90`
   - a new run must **never** start while a previous run is still active (concurrency policy `Forbid`)
   - keep the last **2** successful and the last **1** failed Job
   - a run that could not start within **60** seconds of its schedule is skipped
   - Pods use restart policy `OnFailure`
2. Trigger one run right now by creating a Job `report-manual` **from the CronJob** `report` (do not write a separate Job manifest).
3. Write the name of the Pod created by Job `report-manual` to `{{COURSE}}/pod.txt` (the Pod name only).
4. Suspend both CronJobs, `report` and `old-report`. Do **not** delete anything.

## Hints
- `k create cronjob -h` covers schedule, image and command; the rest needs `k edit` or a YAML file (use `--dry-run=client -o yaml`).
- Fields live under `spec`: `concurrencyPolicy`, `successfulJobsHistoryLimit`, `failedJobsHistoryLimit`, `startingDeadlineSeconds`. `restartPolicy` is in the Pod template.
- `k create job report-manual --from=cronjob/report`
- Suspend with `k patch cronjob ... -p '{"spec":{"suspend":true}}'`.

## Solution
```bash
k -n a01-reports create cronjob report --image=busybox:1.36 --schedule='*/2 * * * *' \
  --dry-run=client -o yaml -- /bin/sh -c 'date; sleep 90' > cj.yaml
# edit cj.yaml: add under spec:
#   concurrencyPolicy: Forbid
#   successfulJobsHistoryLimit: 2
#   failedJobsHistoryLimit: 1
#   startingDeadlineSeconds: 60
# and under jobTemplate.spec.template.spec: restartPolicy: OnFailure
k apply -f cj.yaml
k -n a01-reports create job report-manual --from=cronjob/report
k -n a01-reports get pods -l job-name=report-manual -o jsonpath='{.items[0].metadata.name}' > {{COURSE}}/pod.txt
k -n a01-reports patch cronjob report -p '{"spec":{"suspend":true}}'
k -n a01-reports patch cronjob old-report -p '{"spec":{"suspend":true}}'
```
