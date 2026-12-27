---
id: q18
title: The parking barrier does not answer
topics: services, troubleshooting, deployments
difficulty: medium
weight: 6
minutes: 6
namespaces: q18-parking
source: https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/
---
## Task
Cars are waiting in front of a car park, because nothing can reach the barrier software. In Namespace `q18-parking`, the Service `barrier` should pass requests on port `9000` to the Pods of the Deployment `barrier`. The Pods are healthy, but `curl barrier.q18-parking:9000` fails from every Pod.

Find **everything** that is wrong with the Service and fix it. Its name, type and port stay the same, and the Deployment must not be changed.

## Hints
- `k -n q18-parking get endpointslices` shows whether the Service has found any Pods.
- Compare the selector of the Service with the labels of the Pods.
- A Service can refer to a container port by name. The name must exist in the Pod.
- Test again after each fix. There is more than one mistake.

## Solution
Two mistakes: the selector says `app: barriers`, but the Pods have `app: barrier`. And the target port `http` does not exist, because the container port is named `web`.
```bash
k -n q18-parking get pod --show-labels
k -n q18-parking get deploy barrier -o jsonpath='{.spec.template.spec.containers[0].ports}'
k -n q18-parking edit svc barrier      # selector app: barrier, targetPort: web
k -n q18-parking run tmp --rm -i --restart=Never --image=nginx:1.27-alpine -- curl -s barrier:9000
```
