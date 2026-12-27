---
id: q15
title: Bring the status page back
topics: configmaps, deployments, troubleshooting
difficulty: easy
weight: 6
minutes: 6
namespaces: q15-status
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-pod-configmap/
---
## Task
An internet provider serves its status page with the Deployment `status-page` and the Service `status-page` in Namespace `q15-status`. The Pod is running, but the Service answers with the error `403 Forbidden` instead of the page. You can see this with:

`kubectl -n q15-status exec deploy/status-page -- wget -q -O- http://status-page`

1. Find the cause and correct it. The Service must return the status page, which contains the text `All systems are running`.
2. The Deployment sets the environment variable `REGION` to the fixed value `eu`. Create a ConfigMap `status-settings` with the key `REGION` and the value `eu`, and make the container get its variable `REGION` from this ConfigMap.

The rollout must finish.

## Hints
- `k -n q15-status logs deploy/status-page` shows what the web server complains about.
- Look at where the Deployment gets the folder `/usr/share/nginx/html` from, and which file names that object provides.
- nginx shows the file `index.html` when somebody asks for `/`. Compare this with the keys in `k -n q15-status get cm status-files -o yaml`.
- One key of a ConfigMap becomes a variable with `env[].valueFrom.configMapKeyRef`.
- A change in a mounted ConfigMap can take a minute to reach the Pod. `k -n q15-status rollout restart deploy status-page` does it at once.

## Solution
```bash
k -n q15-status logs deploy/status-page                  # directory index of ".../html/" is forbidden
k -n q15-status get cm status-files -o yaml              # the page is stored under the key home.html
k -n q15-status edit cm status-files                     # rename the key home.html to index.html, then save
k -n q15-status create configmap status-settings --from-literal=REGION=eu
k -n q15-status edit deploy status-page                  # replace the fixed value as below, then save
```
```yaml
        env:
        - name: REGION
          valueFrom:
            configMapKeyRef:
              name: status-settings
              key: REGION
```
```bash
k -n q15-status rollout status deploy status-page
```
Instead of renaming the key you can keep it and map it in the volume of the Deployment (`k -n q15-status edit deploy status-page`):
```yaml
      volumes:
      - name: files
        configMap:
          name: status-files
          items:
          - key: home.html
            path: index.html
```
