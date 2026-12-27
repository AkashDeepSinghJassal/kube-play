---
id: q05
title: Give an outside tool a ServiceAccount token
topics: serviceaccounts, secrets, security
difficulty: medium
weight: 5
minutes: 5
namespaces: q05-weather
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/
---
## Task
A weather station outside the cluster must log in to the Kubernetes API as ServiceAccount `sensor-feed` in Namespace `q05-weather`. The ServiceAccount exists, but it has no long-lived token yet.

1. Create a Secret `sensor-feed-token` that makes Kubernetes issue a long-lived token for `sensor-feed`.
2. Write the **decoded** token to `{{COURSE}}/sensor.token`.
3. Create a Pod `relay-station` in the same Namespace (image `busybox:1.36`, command `sleep 1d`) that uses `sensor-feed` but does **not** have the token of the ServiceAccount mounted.

## Hints
- Kubernetes fills in the token when a Secret has the type `kubernetes.io/service-account-token` and an annotation with the name of the ServiceAccount.
- Search the documentation for "manually create a long-lived API token".
- The values in a Secret are base64-encoded. `k describe secret` shows them decoded.
- `k explain pod.spec | grep -i automount`

## Solution
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: sensor-feed-token
  namespace: q05-weather
  annotations:
    kubernetes.io/service-account.name: sensor-feed
type: kubernetes.io/service-account-token
---
apiVersion: v1
kind: Pod
metadata:
  name: relay-station
  namespace: q05-weather
spec:
  serviceAccountName: sensor-feed
  automountServiceAccountToken: false
  containers:
  - name: relay-station
    image: busybox:1.36
    command: ["sleep", "1d"]
```
```bash
k apply -f relay.yaml          # the objects above
k -n q05-weather get secret sensor-feed-token -o jsonpath='{.data.token}' | base64 -d > {{COURSE}}/sensor.token
```
