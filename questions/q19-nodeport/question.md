---
id: q19
title: Put the radio station on the air
topics: services, networking
difficulty: easy
weight: 4
minutes: 4
namespaces: q19-radio
source: https://kubernetes.io/docs/concepts/services-networking/service/#type-nodeport
---
## Task
A radio station runs two Deployments in Namespace `q19-radio`: `live` (the current programme) and `archive` (old shows). Neither has a Service yet.

1. Create a Service `live` of type **NodePort** for the Pods of Deployment `live`. It has the port `8000` and is reachable from outside on port `30180` of every Node. As the target use the **name** of the container port, not its number.
2. Create a Service `archive` for the Pods of Deployment `archive` that is reachable **only inside the cluster**. It has the port `8100` and sends traffic to port `80` of the Pods.
3. Write the address under which Pods in **any** Namespace can reach the Service `archive` to `{{COURSE}}/address.txt`, in the form `name:port` with the Namespace as part of the name.

In this practice cluster, port `30180` is also forwarded to your computer, so `curl localhost:30180` must work.

## Hints
- `k -n q19-radio expose deploy <name>` creates a Service with the right selector. `--port` and `--target-port` set the ports.
- `k -n q19-radio get deploy live -o yaml` shows the name of the container port under `ports`.
- A fixed node port cannot be given to `expose`. Add the field `spec.ports[].nodePort` afterwards with `k edit svc`, or write the YAML yourself.
- From another Namespace, the DNS name of a Service needs the Namespace after the Service name.

## Solution
```bash
k -n q19-radio get deploy live -o yaml | grep -A2 'ports:'      # the container port is named http
k -n q19-radio expose deploy archive --port=8100 --target-port=80
k -n q19-radio expose deploy live --port=8000 --target-port=http --type=NodePort --dry-run=client -o yaml > {{COURSE}}/live.yaml
```
Add `nodePort: 30180` to the port in `{{COURSE}}/live.yaml`, so that the Service looks like this:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: live
  namespace: q19-radio
spec:
  type: NodePort
  selector:
    app: live
  ports:
  - port: 8000
    targetPort: http
    nodePort: 30180
```
```bash
k apply -f {{COURSE}}/live.yaml
curl localhost:30180
echo archive.q19-radio:8100 > {{COURSE}}/address.txt
```
