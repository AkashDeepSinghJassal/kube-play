---
id: b16
title: Ingress with pathTypes, wildcard host, default backend and TLS
topics: ingress, services
domains: networking
difficulty: medium
weight: 6
minutes: 8
namespaces: b16-edge
cleanup:
source: https://kubernetes.io/docs/concepts/services-networking/ingress/
---
## Task
Namespace `b16-edge` contains four Deployments, each exposed by a Service on port `80`: `api-v1`, `health`, `wild` and `fallback`. The IngressClass `b16-nginx` exists (no controller is installed, so this task is graded on the API objects only). A certificate and key are in `{{COURSE}}/tls.crt` and `{{COURSE}}/tls.key`.

1. Create a TLS Secret `portal-tls` in `b16-edge` from those files.
2. Create an Ingress `portal` in `b16-edge`, and save its manifest as `{{COURSE}}/portal.yaml` (apply that file). It must:
   - use `ingressClassName: b16-nginx`;
   - have a `defaultBackend` that sends everything unmatched to Service `fallback` port `80`;
   - have a rule for host `api.example.test` with two paths: `/v1` with pathType `Prefix` to Service `api-v1` port `80`, and `/health` with pathType `Exact` to Service `health` port `80`;
   - have a rule for the wildcard host `*.example.test` with path `/` with pathType `Prefix` to Service `wild` port `80`;
   - terminate TLS for host `api.example.test` using Secret `portal-tls`.
3. Write the pathType that would match a request for `/v1/x` on `api.example.test` (a single word) to `{{COURSE}}/pathtype.txt`.

## Hints
- `k create ingress --help` shows `--rule` and `--default-backend`; the `Exact` and `Prefix` suffixes go in the rule string. A TLS entry is `--rule=host/path=svc:port,tls=secret`. Editing the generated YAML is also fine.
- `*.example.test` is valid as `spec.rules[].host`.
- `Exact` matches only the identical path; `Prefix` matches on `/`-separated path elements.

## Solution
```bash
k -n b16-edge create secret tls portal-tls --cert={{COURSE}}/tls.crt --key={{COURSE}}/tls.key
echo Prefix > {{COURSE}}/pathtype.txt
```
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: portal, namespace: b16-edge}
spec:
  ingressClassName: b16-nginx
  defaultBackend:
    service: {name: fallback, port: {number: 80}}
  tls:
  - hosts: [api.example.test]
    secretName: portal-tls
  rules:
  - host: api.example.test
    http:
      paths:
      - {path: /v1, pathType: Prefix, backend: {service: {name: api-v1, port: {number: 80}}}}
      - {path: /health, pathType: Exact, backend: {service: {name: health, port: {number: 80}}}}
  - host: "*.example.test"
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: wild, port: {number: 80}}}}
```
Save as `{{COURSE}}/portal.yaml` and `k apply -f` it.
