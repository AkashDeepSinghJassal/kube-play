---
id: q08
title: Bring back the six-screen release
topics: deployments, rollouts
difficulty: medium
weight: 6
minutes: 7
namespaces: q08-cinema
source: https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-back-a-deployment
---
## Task
The cinema's Deployment `tickets` in Namespace `q08-cinema` has been released five times. All releases work. The manager now wants back the release in which the environment variable `SCREENS` had the value `6`. It is not the release before the current one.

1. Find the revision number of that release in the rollout history, and write only this number to `{{COURSE}}/revision.txt`.
2. Return the Deployment to exactly this revision. All replicas must be ready. Do not change the number of replicas.
3. From now on, the Deployment must keep only `3` old revisions.

## Hints
- `k -n q08-cinema rollout history deploy tickets` lists the revisions.
- With `--revision=<n>` the same command prints the Pod template of one revision, including its variables.
- `k rollout undo` has an option to choose the revision.
- The number of old revisions that are kept is the field `spec.revisionHistoryLimit` of the Deployment.

## Solution
```bash
k -n q08-cinema rollout history deploy tickets
k -n q08-cinema rollout history deploy tickets --revision=2     # look at each revision; 2 has SCREENS=6
echo 2 > {{COURSE}}/revision.txt
k -n q08-cinema rollout undo deploy tickets --to-revision=2
k -n q08-cinema rollout status deploy tickets
k -n q08-cinema patch deploy tickets -p '{"spec":{"revisionHistoryLimit":3}}'
```
Note the number before you roll back: the restored revision gets a new number (`6`) and `2` disappears from the history.
