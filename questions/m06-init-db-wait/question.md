---
id: m06
title: Orders stuck waiting for the database
topics: initcontainers, services, logging, troubleshooting
domains: design-build, networking, observability
difficulty: hard
mixed: true
weight: 10
minutes: 13
namespaces: m06-orders
source: https://kubernetes.io/docs/concepts/workloads/pods/sidecar-containers/
---
## Task
In Namespace `m06-orders`, Deployment `orders` (1 replica) never becomes Ready: its Pod is stuck in `Init:0/1`. The init container `wait-db` keeps requesting `http://db` and only finishes once the Service `db` answers. Deployment `db` (`nginx:1.27-alpine`, Pods labelled `app=db`) and Service `db` (port 80) exist, but the app cannot reach the database.

1. **Find and fix both faults** on the `db` side, so that `http://db` answers inside the Namespace and `orders` becomes Ready. Do not change the `wait-db` init container, do not remove it, and keep the `db` image.
2. Add a **native sidecar** container `tail` to the `orders` Pod template: image `busybox:1.36`, `restartPolicy: Always`, command `tail -n+1 -F /var/log/nginx/access.log`. Add an `emptyDir` volume `logs` and mount it at `/var/log/nginx` in **both** `tail` and the main `web` container, so that the sidecar sees the nginx access log.
3. Save the logs of the `wait-db` init container of the running `orders` Pod to `{{COURSE}}/init.txt`.
4. Save the IP address the Service `db` sends traffic to (its single endpoint) to `{{COURSE}}/ep.txt`, just the address.

When you are done the `orders` Pod is `Running` with all containers ready, and requests to nginx in `web` show up in the `tail` container logs.

## Hints
- `kubectl -n m06-orders get pods,svc,endpoints` and `describe` show what is wrong; `kubectl logs <pod> -c wait-db` shows what the init container sees.
- A Service only sends traffic to Pods that match its selector **and** are Ready.
- Native sidecars are entries in `initContainers` that have `restartPolicy: Always`.
- nginx writes `access.log` as a file only when `/var/log/nginx` is a real directory (here: the emptyDir); otherwise the file is a link to stdout.

## Solution
```bash
N="-n m06-orders"
kubectl $N get endpoints db                         # empty
kubectl $N get svc db -o jsonpath='{.spec.selector}'   # app: dbs  (typo)
kubectl $N patch svc db --type merge -p '{"spec":{"selector":{"app":"db"}}}'
kubectl $N patch deploy db --type json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
kubectl $N rollout status deploy/db
```
Then edit Deployment `orders` (`kubectl edit`):
```yaml
spec:
  template:
    spec:
      initContainers:
      - name: wait-db            # unchanged
        ...
      - name: tail
        image: busybox:1.36
        restartPolicy: Always
        command: ["sh", "-c", "tail -n+1 -F /var/log/nginx/access.log"]
        volumeMounts:
        - name: logs
          mountPath: /var/log/nginx
      containers:
      - name: web
        ...
        volumeMounts:
        - name: logs
          mountPath: /var/log/nginx
      volumes:
      - name: logs
        emptyDir: {}
```
```bash
kubectl $N rollout status deploy/orders
POD=$(kubectl $N get pod -l app=orders -o name | head -1)
kubectl $N logs $POD -c wait-db > {{COURSE}}/init.txt
kubectl $N get endpoints db -o jsonpath='{.subsets[0].addresses[0].ip}' > {{COURSE}}/ep.txt
```
