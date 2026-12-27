---
name: ckad-trainer
description: Build and run CKAD-style Kubernetes practice in the kube-play simulator. Use when the user wants new practice questions or a new exam simulation (researched from kubernetes.io docs, the CKAD curriculum, blogs/Medium), wants drills targeted at their weak topics/mistakes, wants their attempts reviewed, or wants the kube-play cluster/dashboard started.
---

# CKAD trainer (kube-play)

The kube-play repo root holds the `kp` CLI. It manages a kind cluster, namespaced practice questions with automatic graders,
and a dashboard. Read `references/authoring.md` before writing any question.

## Start / check the environment
```bash
./kp cluster status || ./kp cluster up      # Docker Desktop must be running
./kp dashboard                               # http://localhost:8800 (has an embedded terminal; --no-terminal disables it)
./kp list
```

## Workflow A: "make me new questions / a new simulation"
1. **Research.** Use web search and fetch, and prefer primary sources:
   - the CKAD curriculum: https://github.com/cncf/curriculum (current CKAD PDF), and https://training.linuxfoundation.org/certification/certified-kubernetes-application-developer-ckad/
   - kubernetes.io task pages for each domain, for example /docs/tasks/configure-pod-container/, /docs/concepts/services-networking/network-policies/, /docs/tasks/run-application/
   - community question collections (Medium articles, GitHub "ckad exercises" repos). Use them for *ideas* only and write every scenario in your own words. Never copy a question verbatim from a paid simulator.
2. **Plan.** Make a table of ids, titles, topics, difficulty and what the learner must do. Cover every curriculum domain.
   - Application Design and Build 20%: images, Jobs/CronJobs, multi-container, volumes.
   - Application Deployment 20%: Deployments, rolling updates and rollbacks, blue/green and canary, Helm, Kustomize.
   - Application Observability and Maintenance 15%: probes, logs, debugging, API deprecations.
   - Application Environment, Configuration and Security 25%: CRDs, RBAC, ServiceAccounts, SecurityContext, resources, quotas, LimitRanges, ConfigMaps, Secrets.
   - Services and Networking 20%: Services, Ingress, NetworkPolicy.
3. **Build.** Write each question folder following `references/authoring.md`. Large batches can go to parallel subagents (Sonnet), each in its own git worktree and branch, one per batch of 4–6 questions.
4. **Prove.** Run `./kp selftest <ids>` until every row is PASS. Then have a cheap model (Haiku) solve 2–3 questions blind from `./kp show <id>`, and run `./kp check`. If it fails because the wording was ambiguous, fix the task text, not the grader.
5. **Exam set.** Add `exams/<name>.txt`:
   ```
   # title: CKAD Simulation 3
   # minutes: 120
   q01
   a05
   ```
6. **Ship.** Each batch gets its own branch, several focused commits and a PR or merge into `main`, with a GitHub issue per batch where the user uses GitHub.

## Workflow B: "drill my weak spots"
1. Run `./kp stats` (or read `data/attempts.jsonl`). Topics are sorted weakest first. Each topic lists its failing checks, first-try failures, and attempts that used hints or the solution.
2. Read the failed check names. They say *what* went wrong. Examples: "PVC bound to PV" fails → storageClassName pitfalls; "egress to api allowed" fails → NetworkPolicy ports after Service DNAT.
3. Generate 3–5 new `dNN` questions that hit the same concept from a different angle: a new scenario, a twist, and a troubleshooting variant. Also add one easy warm-up for the weakest topic.
4. Selftest them, then tell the user their ids (they appear in Bank and Practice; do not add an exam set for them) and which concepts each drill targets.

## Workflow C: review an attempt with the user
Run `./kp check <id>`, or read the last attempt for that id in `data/attempts.jsonl`. Explain each failed check: what the
grader expected, the kubectl command that reveals it, and the doc page that covers it. Do not just paste the solution.
Ask what they tried first.

## Conventions
- **Do not test shell skills.** The learner practises Kubernetes. If a task needs a non-kubectl command beyond `echo`, `cat`, redirection or a single simple `grep` (loops, `tail -F`, `tr`/`sort`/`awk` pipelines, `openssl`, `wget` flags, config file syntax, JSON quoting), put the exact ready-to-copy command in the Task text. kubectl, helm, docker and JSONPath stay for the learner to work out.
- One namespace (or more) per question, named `<id>-<word>`. File work goes under `course/<id>/` (`{{COURSE}}` in the task text).
- The context is `kind-ckad`. Never touch other kube contexts.
- Questions must be original: your own scenario and wording, never copied from a paid simulator.

## Reviewing a finished exam

When the user asks for a review of an exam they took, read `data/exams/<exam_id>.json` (ids are in `data/exams.jsonl`).
Each row has the task, the reference solution, every check with what the grader found, and `changes`: what the user
created or changed. Compare them, quote the user's own wrong line next to the corrected one, and write
`data/exams/<exam_id>.review.json` as `{"overall": "markdown", "questions": {"q01": "markdown", ...}}`. The dashboard
shows it inside the exam report. For questions without an answer, describe the fastest route instead of a mistake.
Do not change the recorded score.
