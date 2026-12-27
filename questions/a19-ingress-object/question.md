---
id: a19
title: Ingress with TLS, multiple paths and annotation
topics: ingress, services, networking, secrets
difficulty: medium
weight: 7
minutes: 9
namespaces: a19-shop
cleanup: ingressclass/a19-nginx
source: inspired by https://kubernetes.io/docs/concepts/services-networking/ingress/
---
## Task
Namespace `a19-shop` runs two apps with Services `app-v1` and `app-v2`. An IngressClass `a19-nginx` exists (no controller is installed; only the objects are graded).

1. Create a self-signed certificate for `shop.example.test` (RSA 2048, 365 days, `CN=shop.example.test`) as `{{COURSE}}/tls.crt` and `{{COURSE}}/tls.key`. Use this command as is:
   ```
   openssl req -x509 -nodes -newkey rsa:2048 -days 365 -subj "/CN=shop.example.test" -keyout {{COURSE}}/tls.key -out {{COURSE}}/tls.crt
   ```
2. Create a TLS Secret `shop-tls` in `a19-shop` from them.
3. Create Ingress `shop` in `a19-shop`:
   - `ingressClassName: a19-nginx`
   - host `shop.example.test`, also listed under `tls` with Secret `shop-tls`
   - path `/` (pathType **Prefix**) to Service `app-v1`
   - path `/v2` (pathType **Prefix**) to Service `app-v2`
   - path `/status` (pathType **Exact**) to Service `app-v2`
   - annotation `nginx.ingress.kubernetes.io/rewrite-target: /`
   - every backend must use the port the target Service actually exposes (look it up; the two Services differ)
4. Save the output of `kubectl describe ingress shop -n a19-shop` to `{{COURSE}}/describe.txt` (it must show no `<error: endpoints ... not found>` for any backend).

## Hints
- `k get svc -n a19-shop` shows the ports. `k get ep` proves a Service has endpoints.
- `openssl req -x509 -nodes -newkey rsa:2048 -days 365 -keyout ... -out ... -subj "/CN=..."`
- `k create secret tls shop-tls --cert=... --key=...`
- `k create ingress shop --class=a19-nginx --rule="shop.example.test/=app-v1:80,tls=shop-tls" --rule=...` works, but the annotation and Exact path are easier to finish in YAML. `k create ingress --dry-run=client -o yaml` is a good start.
- Path type goes on each path entry; `--rule` suffixes `*` make Prefix, no suffix means Exact.

## Solution
```bash
cd {{COURSE}}
openssl req -x509 -nodes -newkey rsa:2048 -days 365 -keyout tls.key -out tls.crt -subj "/CN=shop.example.test"
k -n a19-shop create secret tls shop-tls --cert=tls.crt --key=tls.key
k -n a19-shop get svc          # app-v1:80, app-v2:8080
```
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: shop
  namespace: a19-shop
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  ingressClassName: a19-nginx
  tls:
  - hosts: [shop.example.test]
    secretName: shop-tls
  rules:
  - host: shop.example.test
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: app-v1, port: {number: 80}}}}
      - {path: /v2, pathType: Prefix, backend: {service: {name: app-v2, port: {number: 8080}}}}
      - {path: /status, pathType: Exact, backend: {service: {name: app-v2, port: {number: 8080}}}}
```
```bash
k -n a19-shop describe ingress shop > {{COURSE}}/describe.txt
```
