---
id: b09
title: TLS, registry and generic Secrets consumed by a Pod
topics: secrets, pods
domains: config-security
difficulty: medium
weight: 6
minutes: 8
namespaces: b09-secrets
cleanup:
source: https://kubernetes.io/docs/concepts/configuration/secret/
---
## Task
Namespace `b09-secrets` exists. A self-signed certificate and key were generated for you at `{{COURSE}}/tls.crt` and `{{COURSE}}/tls.key`. In Namespace `b09-secrets`:

1. Create a Secret `web-tls` of type `kubernetes.io/tls` from those two files.
2. Create a Secret `regcred` of type `kubernetes.io/dockerconfigjson` for registry server `registry.example.test`, username `ci`, password `s3cret`, email `ci@example.test`.
3. Create a generic (`Opaque`) Secret `db` with keys `user=admin` and `pass=hunter2`.
4. Create a Pod `app` (image `busybox:1.36`, command `sleep 3600`) that:
   - loads **all** keys of Secret `db` as environment variables using `envFrom` with the prefix `DB_`, so the variables are `DB_user` and `DB_pass`;
   - uses `regcred` as an image pull secret;
   - mounts Secret `web-tls` read-only at `/tls`, with file mode `0400` for the files.
5. Print the value of the environment variable `DB_pass` from inside the running Pod and save it to `{{COURSE}}/pass.txt`.

## Hints
- `k create secret tls --help`, `k create secret docker-registry --help`, `k create secret generic --help`
- `envFrom: [{prefix: DB_, secretRef: {name: db}}]`
- A Secret volume has `defaultMode`, which is written in octal in YAML as `0400` (`256` in JSON).
- `k -n b09-secrets exec app -- printenv DB_pass > {{COURSE}}/pass.txt`

## Solution
```bash
k -n b09-secrets create secret tls web-tls --cert={{COURSE}}/tls.crt --key={{COURSE}}/tls.key
k -n b09-secrets create secret docker-registry regcred --docker-server=registry.example.test \
  --docker-username=ci --docker-password=s3cret --docker-email=ci@example.test
k -n b09-secrets create secret generic db --from-literal=user=admin --from-literal=pass=hunter2
```
```yaml
apiVersion: v1
kind: Pod
metadata: {name: app, namespace: b09-secrets}
spec:
  imagePullSecrets: [{name: regcred}]
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "3600"]
    envFrom:
    - prefix: DB_
      secretRef: {name: db}
    volumeMounts:
    - {name: tls, mountPath: /tls, readOnly: true}
  volumes:
  - name: tls
    secret: {secretName: web-tls, defaultMode: 0400}
```
```bash
k -n b09-secrets exec app -- printenv DB_pass > {{COURSE}}/pass.txt
```
