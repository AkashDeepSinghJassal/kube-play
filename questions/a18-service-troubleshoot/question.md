---
id: a18
title: Service with no endpoints, NodePort and headless
topics: services, networking, troubleshooting
difficulty: hard
mixed: true
weight: 8
minutes: 10
namespaces: a18-shop
source: inspired by https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/
---
## Task
In Namespace `a18-shop`, Deployment `api` (2 replicas, `httpd:2.4-alpine`, label `app=api`) is fronted by Service `api`, but calling it from Pod `client` (`wget -qO- -T 3 http://api`) fails and `k get endpoints api` is empty. There is more than one problem; find and fix **all** of them (change the existing Service and Deployment, do not recreate the app under another name). The httpd image serves a page at `/` on container port 80.

Then:

1. `curl`-style test from Pod `client`: write the response body of `http://api` to `{{COURSE}}/out.txt`.
2. Write the fully qualified in-cluster DNS name of Service `api` (`<svc>.<ns>.svc.cluster.local`) to `{{COURSE}}/fqdn.txt`.
3. Create a Service `api-np` of type **NodePort** for the same Pods: port `80`, targetPort `80`, **nodePort 30280**.
4. Create a **headless** Service `api-hl` for the same Pods (port 80). Write the number of Pod IPs that `api-hl` resolves to (`nslookup` from `client`) to `{{COURSE}}/hl-count.txt` (just the number).

## Hints
- `k get endpoints api`, `k describe svc api`, `k get pods -o wide --show-labels`, compare selector with labels.
- Pods that are not Ready are not added to endpoints: look at `k describe pod` events for the probe.
- Probe path must return a 2xx/3xx. Edit the Deployment (`k edit deploy api` or `k patch`) and let it roll.
- A headless Service has `clusterIP: None`. `k create svc clusterip api-hl --clusterip=None --tcp=80:80` (selector defaults to `app=api-hl`, so fix it, or write YAML).
- `k create svc nodeport api-np --tcp=80:80 --node-port=30280` has the same selector caveat. Use `k expose deploy api --name=api-np --type=NodePort --port=80` and patch the nodePort, or YAML.

## Solution
```bash
k -n a18-shop get ep api                                  # empty
k -n a18-shop get pods --show-labels                      # app=api, not Ready
k -n a18-shop describe pod -l app=api | grep -i readiness # 404 on /healthz
k -n a18-shop patch svc api --type=json -p '[{"op":"replace","path":"/spec/selector","value":{"app":"api"}},{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]'
k -n a18-shop patch deploy api --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
k -n a18-shop rollout status deploy api
k -n a18-shop exec client -- wget -qO- -T 3 http://api > {{COURSE}}/out.txt
echo api.a18-shop.svc.cluster.local > {{COURSE}}/fqdn.txt
```
```yaml
apiVersion: v1
kind: Service
metadata: {name: api-np, namespace: a18-shop}
spec:
  type: NodePort
  selector: {app: api}
  ports: [{port: 80, targetPort: 80, nodePort: 30280}]
---
apiVersion: v1
kind: Service
metadata: {name: api-hl, namespace: a18-shop}
spec:
  clusterIP: None
  selector: {app: api}
  ports: [{port: 80, targetPort: 80}]
```
```bash
k -n a18-shop exec client -- nslookup api-hl   # count the Address lines after Name: (busybox may exit 1, ignore)
echo 2 > {{COURSE}}/hl-count.txt
```
