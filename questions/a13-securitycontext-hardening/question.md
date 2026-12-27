---
id: a13
title: Harden an nginx Deployment
topics: securitycontext, security, troubleshooting
difficulty: hard
mixed: true
weight: 8
minutes: 10
namespaces: a13-lock
source: https://kubernetes.io/docs/tasks/configure-pod-container/security-context/
---
## Task
Namespace `a13-lock` contains Deployment `locked` (1 replica, container `web`, image `nginx:1.27-alpine`) that runs as root with a writable filesystem, and a ConfigMap `nginx-conf` holding a ready-made `nginx.conf` (listens on port **8080**, pid file and temp paths under `/tmp`).

Harden the Deployment so that it still serves traffic:

1. Mount the `nginx.conf` key of ConfigMap `nginx-conf` at `/etc/nginx/nginx.conf` (single file, use `subPath`).
2. Pod level: `runAsUser: 101`, `runAsNonRoot: true`, `fsGroup: 2000`, seccomp profile `RuntimeDefault`.
3. Container `web`: `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, drop **ALL** capabilities.
4. Give nginx a writable `emptyDir` volume mounted at `/tmp`, so it can start with the read-only root filesystem.
5. Expose containerPort `8080`.

The Pod must become Ready and answer on port 8080 with the body `locked ok`.

## Hints
- `k -n a13-lock get cm nginx-conf -o yaml` shows which paths nginx writes to.
- `securityContext` exists at Pod level and at container level; the fields are split between them.
- Read-only root plus a non-root user means every written path needs a volume.
- If the Pod crashes, `k logs` tells you the path it cannot write.

## Solution
```bash
k -n a13-lock edit deploy locked
```
```yaml
    spec:
      securityContext:
        runAsUser: 101
        runAsNonRoot: true
        fsGroup: 2000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports:
        - containerPort: 8080
        securityContext:
          readOnlyRootFilesystem: true
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
        volumeMounts:
        - name: conf
          mountPath: /etc/nginx/nginx.conf
          subPath: nginx.conf
        - name: tmp
          mountPath: /tmp
      volumes:
      - name: conf
        configMap:
          name: nginx-conf
      - name: tmp
        emptyDir: {}
```
