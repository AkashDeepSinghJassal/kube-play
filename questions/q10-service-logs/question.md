---
id: q10
title: Put the cafe specials on the menu Service
topics: services, logging
difficulty: easy
weight: 4
minutes: 5
namespaces: q10-cafe
source: https://kubernetes.io/docs/concepts/services-networking/service/#multi-port-services
---
## Task
A cafe serves its menu from the Pod `menu` in Namespace `q10-cafe`. The Service `menu` already sends port **80** to the Pod and works. The same web server also serves a page with today's specials on container port **8080**, which the Service does not offer yet.

1. Add a second port to the Service `menu`: port **8600**, named `specials`, which sends traffic to port **8080** of the Pod. Port 80 must keep working. A Service with two ports needs a name for each of them, so give the old port a name too (any name).
2. Visitors keep asking for a page that does not exist, and the web server answers with `404`. Find that page in the logs of Pod `menu` and write only its path (it starts with `/`) to `{{COURSE}}/missing-page.txt`.

## Hints
- `k -n q10-cafe edit svc menu` lets you add an entry to `spec.ports`.
- Each entry has `name`, `port` and `targetPort`.
- `k -n q10-cafe logs menu` shows one line for every request, with the path and the status code.
- `k -n q10-cafe logs menu | grep ' 404 '`

## Solution
```bash
k -n q10-cafe edit svc menu
```
```yaml
spec:
  ports:
  - name: web
    port: 80
    targetPort: 80
  - name: specials
    port: 8600
    targetPort: 8080
```
```bash
k -n q10-cafe logs menu | grep ' 404 '                  # GET /brunch.html
echo /brunch.html > {{COURSE}}/missing-page.txt
```
