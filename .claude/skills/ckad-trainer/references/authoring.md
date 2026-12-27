# Authoring kube-play questions

Every question is a folder `questions/<id>-<slug>/` with four files. Copy a finished question
(`q03-job`, `q05-sa-token`, `q04-helm`) as a template.

| file | purpose |
|---|---|
| `question.md` | frontmatter + `## Task`, `## Hints`, `## Solution` |
| `setup.sh` | builds the starting state (namespaces, broken resources, files under `$COURSE_DIR`) |
| `verify.py` | grades the cluster/files, prints results via `kcheck.Checker` |
| `solution.sh` | reference solution, run by `./kp selftest` to prove the verifier |
| `reset.sh` *(optional)* | extra cleanup beyond namespaces (docker containers, etc.) |

## IDs and namespaces

- Simulation 1 uses ids `q01`…`q25`. Simulation 2 (advanced) uses `a01`…`a20`. New generated drills use `d01`… . The question bank uses `b01`… for single-topic drills and `m01`… for mixed multi-domain questions.
- Each question owns its namespaces, named `<id>-<word>`, for example `q08-cinema` or `a03-orbit`. Never share a namespace between questions.
- List every namespace in the frontmatter `namespaces:` field. Reset deletes them.
- Name cluster-scoped objects (PV, StorageClass, ClusterRole, IngressClass, PriorityClass, …) with the id prefix too, for example `q12-museum-pv`.
  - If setup creates them, label them with `own <kind>/<name>` in setup.sh.
  - If the user creates them, list them in `cleanup:`, for example `cleanup: pv/q12-museum-pv, storageclass/q13-ondemand`.

## question.md

```markdown
---
id: q08
title: Roll back a broken rollout
topics: deployments, rollouts, troubleshooting      # comma list, lowercase, reuse existing topic names
difficulty: easy | medium | hard
weight: 6            # points; roughly 2 (trivial) to 10 (multi-part)
minutes: 6           # realistic exam time
namespaces: q08-cinema
domains:             # optional override, comma list of domain keys; normally derived from topics
mixed: false         # true for multi-domain questions (see below)
cleanup:             # optional cluster-scoped leftovers
source: original | inspired by <where> | https://kubernetes.io/docs/...
---
## Task
Exam-style prose. Be exact about names, images (with tag), ports, paths and counts.
Use {{COURSE}} for the question's file folder (it becomes an absolute path).
## Hints
- one hint per bullet, from vague to specific
## Solution
Commands + YAML, as an examiner's answer key would show them.
```

Existing topic names, which you should reuse so the weak-topic stats group correctly:
`namespaces, labels, annotations, kubectl-output, jsonpath, pods, jobs, cronjobs, yaml-authoring, helm,
serviceaccounts, secrets, configmaps, security, securitycontext, probes, deployments, rollouts, services,
networking, networkpolicy, storage, pv-pvc, storageclass, containers, images, logging, sidecars,
initcontainers, multi-container, resources, quotas, limitranges, rbac, troubleshooting, ingress, kustomize,
deployment-strategies, api-deprecations, crds, scheduling, volumes, daemonsets, debugging, monitoring, events,
operators, admission, autoscaling, dns`

## Domains, mixed questions and id prefixes

The dashboard Bank view and `./kp list --domain` group questions by the five CKAD exam domains (keys, in order):
`design-build` (20%), `deployment` (20%), `observability` (15%), `config-security` (25%), `networking` (20%).
They are derived from `topics:` via `TOPIC_DOMAIN` in `engine/core.py` (deduped, in domain order; unmapped
topics contribute nothing; if nothing maps the question is `design-build`):

| domain | topics |
|---|---|
| design-build | jobs, cronjobs, pods, containers, images, multi-container, sidecars, initcontainers, storage, pv-pvc, storageclass, volumes, scheduling, daemonsets |
| deployment | deployments, rollouts, deployment-strategies, helm, kustomize |
| observability | probes, logging, troubleshooting, debugging, api-deprecations, monitoring, kubectl-output, jsonpath, events |
| config-security | configmaps, secrets, serviceaccounts, security, securitycontext, rbac, resources, quotas, limitranges, crds, operators, admission, autoscaling |
| networking | services, networking, networkpolicy, ingress, dns |
| (none) | namespaces, labels, annotations, yaml-authoring |

- `domains: networking, deployment` in the frontmatter is optional and overrides the derivation. Use it when the
  topic list would give a misleading result.
- `mixed: true` marks a question that deliberately combines 2-3 domains (for example a Deployment fix plus a
  NetworkPolicy plus a Secret). Give it `difficulty: hard` and make sure its topics (or `domains:`) cover those domains.
- Id prefixes: `b01`… bank single-topic drills (one domain, usually easy/medium), `m01`… mixed questions.
  Namespaces are still `<id>-<word>`.
- Reuse existing topic names; if you add a new topic, add it to `TOPIC_DOMAIN` so it counts toward a domain.

## setup.sh

```bash
source "$KP_ROOT/engine/lib.sh"     # gives: k (kubectl --context), mkns, kapply, own, wait_deploy, wait_pod, course
mkns q08-cinema
kapply <<'Y'
...yaml...
Y
course tickets.yaml <<'Y'          # writes $COURSE_DIR/tickets.yaml
...
Y
```
- It must be **idempotent after reset** and finish in under about 90 seconds.
- Use only preloaded images where possible: `nginx:1.27-alpine nginx:1.26-alpine busybox:1.36 httpd:2.4-alpine alpine:3.20`. To add an image, append it to `cluster/images.txt`.
- For "broken" scenarios, build the real history (apply v1, wait, apply v2 …) so `rollout history` looks authentic.
- Env available: `KCTX COURSE_DIR QID QDIR KP_ROOT LABEL_KEY`.
- The cluster is kind v1.37 with 3 nodes (`ckad-control-plane`, `ckad-worker`, `ckad-worker2`). kindnet enforces NetworkPolicy. The default StorageClass is `standard` (rancher local-path, WaitForFirstConsumer). There is no ingress controller unless a question installs one, a local registry at `localhost:5001`, and a Helm repo `kp` at http://localhost:8879 (charts: webapp 1.0.0/1.1.0/1.2.0, httpd-site 3.1.0).

## verify.py

```python
from kcheck import *
c = Checker()
d = get("deploy", "tickets", "q08-cinema")           # dict or None
c.check("Deployment exists", d is not None, "not found", weight=2)
c.check("image fixed", jp(container(d), "image") == "nginx:1.27-alpine", f"image={jp(container(d),'image')}")
c.done()
```
Helpers (see `engine/kcheck.py`): `can_i, wrong, ready_info, get, items, jp, container, pod_spec, pods_of, is_ready, deploy_ready,
wait_until, secret_data, exec_, logs, curl (from in-cluster probe pod), curl_from (wget inside a given pod),
course, read, yaml_doc(s) (parse user YAML without PyYAML), run_script, kubectl`.

Rules:
- **Grade outcomes, not keystrokes.** Accept any valid way of reaching the state, for example `k expose` versus YAML, or `command` versus `args`, or a native sidecar (`initContainers` with `restartPolicy: Always`) versus a regular sidecar.
- Each requirement in the task gets its own check with a clear name. The `detail` string says what was found, so the learner knows what to fix.
- Give heavier `weight` to the core skill being tested.
- Use `wait_until(..., timeout)` for things that take time, such as rollouts, Jobs and readiness. Keep the total verify time under about 60 seconds.
- A freshly set-up question **must not** pass. A correct solution **must** reach 100%.
- Never mutate the cluster in verify.py, except through read-only exec/curl.

## solution.sh

Non-interactive shell (`source "$KP_ROOT/engine/lib.sh"` first). Edit YAML with `kapply <<'Y'`, `k patch`,
`sed`, or `python3`. Wait for readiness at the end so verify sees the final state.

## Prove it

```bash
./kp selftest q08            # must print PASS: setup ok, fresh% < 100, solution ok, solved% = 100
./kp setup q08 && ./kp check q08   # what the learner sees
```
After selftest, a blind solve by a cheap model (Haiku) from `./kp show <id>` alone is the best test
that the task text is unambiguous.
