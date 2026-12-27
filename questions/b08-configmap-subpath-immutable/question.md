---
id: b08
title: Immutable ConfigMap swap with subPath mounts
topics: configmaps, deployments
domains: config-security
difficulty: medium
weight: 6
minutes: 8
namespaces: b08-site
source: https://kubernetes.io/docs/concepts/configuration/configmap/#configmap-immutable
---
## Task
In Namespace `b08-site`, Deployment `site` (image `nginx:1.27-alpine`) serves a static site behind Service `site` (port 8080). Requests to `site:8080` currently fail, because the nginx server configuration comes from the **immutable** ConfigMap `site-v1`, which makes nginx listen on port 8081. An immutable ConfigMap cannot be edited, so you must replace it.

1. Create a new **immutable** ConfigMap `site-v2` with a single key `default.conf` that makes nginx listen on port `8080` and serve `/usr/share/nginx/html`. Write the manifest to `{{COURSE}}/site-v2.yaml` and apply it from that file. Use this as the content of `default.conf`:
   ```
   server {
     listen 8080;
     location / { root /usr/share/nginx/html; index index.html; }
   }
   ```
2. Change Deployment `site` so the nginx config now comes from `site-v2` instead of `site-v1`. It must still be mounted at `/etc/nginx/conf.d/default.conf` using `subPath`.
3. Mount the (existing) ConfigMap `site-index` at `/usr/share/nginx/html/index.html` using `subPath`, so the site serves its `index.html` key.

Leave `site-v1` and `site-index` unchanged. When done, an in-cluster request to `http://site:8080` must return `hello b08`, and the Deployment must be fully rolled out.

## Hints
- `immutable: true` is a top-level field of the ConfigMap (next to `data`).
- With `subPath`, the mount `mountPath` is the full file path and `subPath` is the key name.
- Changing the pod template triggers a rollout; wait for it.

## Solution
```yaml
# {{COURSE}}/site-v2.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: site-v2
  namespace: b08-site
immutable: true
data:
  default.conf: |
    server {
      listen 8080;
      location / { root /usr/share/nginx/html; index index.html; }
    }
```
```bash
kubectl apply -f {{COURSE}}/site-v2.yaml
kubectl -n b08-site edit deploy site
# volumes:  conf -> configMap site-v2 ; index -> configMap site-index
# volumeMounts:
#   - {name: conf,  mountPath: /etc/nginx/conf.d/default.conf, subPath: default.conf}
#   - {name: index, mountPath: /usr/share/nginx/html/index.html, subPath: index.html}
kubectl -n b08-site rollout status deploy site
```
