---
id: q14
title: Give the mailer its new password
topics: secrets, configmaps, deployments
difficulty: medium
weight: 8
minutes: 8
namespaces: q14-post
source: https://kubernetes.io/docs/concepts/configuration/secret/
---
## Task
The Deployment `mailer` in Namespace `q14-post` sends e-mail with 2 replicas. Its containers load every key of the Secret `smtp-login` and of the ConfigMap `mail-settings` as environment variables.

1. The password was changed at the mail provider. The new one is in `{{COURSE}}/new-password.txt`. Put it into the key `SMTP_PASSWORD` of the Secret `smtp-login`, exactly as it is in the file. The key `SMTP_USER` must keep its value.
2. Somebody stored the key `API_TOKEN` in the ConfigMap `mail-settings`, although it is confidential. Move it: add `API_TOKEN` with the same value to the Secret `smtp-login`, and remove it from the ConfigMap. The other keys of the ConfigMap stay as they are.
3. Make sure that the running Pods use the new values. They must still have the variable `API_TOKEN`.

The Pods must keep getting these variables from the Secret. Do not write any values into the Deployment.

## Hints
- `k -n q14-post get secret smtp-login -o yaml` and `k -n q14-post get cm mail-settings -o yaml` show what is there now.
- Values under `data` of a Secret are base64 encoded. Under `stringData` you can write plain text, and `k patch` accepts it.
- Environment variables are only read when a container starts. Look at `k rollout -h`.
- `k -n q14-post rollout restart deploy mailer`

## Solution
```bash
k -n q14-post patch secret smtp-login -p "{\"stringData\":{\"SMTP_PASSWORD\":\"$(cat {{COURSE}}/new-password.txt)\"}}"

k -n q14-post get cm mail-settings -o yaml          # read the value of API_TOKEN
k -n q14-post patch secret smtp-login -p '{"stringData":{"API_TOKEN":"tok-7Qm2-Lx9-post"}}'
k -n q14-post patch cm mail-settings --type=json -p '[{"op":"remove","path":"/data/API_TOKEN"}]'

k -n q14-post rollout restart deploy mailer
k -n q14-post rollout status deploy mailer
k -n q14-post exec deploy/mailer -- env | grep -E 'SMTP|API_TOKEN'
```
`k edit` works as well. In a Secret, add a `stringData` section instead of encoding the values yourself:
```yaml
stringData:
  SMTP_PASSWORD: <content of new-password.txt>
  API_TOKEN: tok-7Qm2-Lx9-post
```
```bash
k -n q14-post edit secret smtp-login        # saving the editor applies the change
```
