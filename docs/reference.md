# kube-play reference

The details behind the [README](../README.md).

## Command line

```bash
./kp cluster up          # kind cluster "ckad" (1 control plane + 2 workers), local registry
                         # localhost:5001, Helm chart repo http://localhost:8879, preloaded images
./kp list                # all questions and your best score
./kp setup q03           # create the question's namespace(s) and starting state
./kp show q03            # read the task (or use the dashboard)
# ... solve it with kubectl / helm (each task says which namespace and context to use) ...
./kp check q03           # grade it: per-check results and a score
./kp reset q03           # tear it down to try again
```

All `./kp` commands use the `kind-ckad` kube context only. Your own `kubectl` uses whatever context is
current. `./kp setup` and the dashboard check it and warn if it is not `kind-ckad`
(fix with `kubectl config use-context kind-ckad`); `./kp cluster up` selects this context; after that, kube-play never switches
your context or namespace for you.
Choosing the context and namespace is part of each task. Each question lives in its own namespace(s),
labelled `kube-play/question=<id>`. Files the task asks you to write go under `course/<id>/`.

## Simulations

| Set | Questions | Time | Content |
|-----|-----------|------|---------|
| `exams/sim-1.txt` | 20 of q01-q25 | 120 min | Core CKAD topics: namespaces, Helm, Jobs, multi-container pods, probes, Deployments and rollouts, Services, NetworkPolicy, ConfigMaps and Secrets, SecurityContext, ServiceAccounts, resources, storage, logging, image build and registry |
| `exams/sim-2.txt` | a01-a20 | 120 min | Harder set built from the CKAD curriculum and kubernetes.io docs: canary and blue/green, Kustomize, Helm upgrade and rollback, API deprecations, debugging, startup probes, RBAC, Pod Security Admission, projected volumes, LimitRange and ResourceQuota, CRDs, Ingress, multi-policy NetworkPolicy  |
| `exams/drill-rbac.txt` | b17-b20, a12 | 40 min | ServiceAccounts, Roles, RoleBindings and ClusterRoles, from basic to hard |

Run a whole set timed from the dashboard's **Exam** view.

## Question bank

Every question is tagged with the CKAD exam domains it covers (Application Design and Build 20%,
Application Deployment 20%, Application Observability and Maintenance 15%, Application Environment,
Configuration and Security 25%, Services and Networking 20%). Domains are derived from the `topics:`
frontmatter, or set explicitly with `domains:`. Questions marked `mixed: true` span 2-3 domains.
Ids: `q` sim 1, `a` sim 2, `b` single-topic bank drills, `m` mixed bank drills.

```bash
./kp list --domain networking                 # filter by domain (design-build, deployment, observability, config-security, networking)
./kp list --tag helm --tag rollouts           # --tag is repeatable; all tags must match
./kp list --difficulty hard --mixed --status untried
./kp random --domain config-security         # one random matching question
./kp stats                                    # includes the per-domain breakdown
```

The dashboard opens on the **Bank** view: domain, topic, difficulty, mixed and status filters, text search,
a coverage strip with your average per domain, and "Practice a random one". Filters live in the URL hash,
so `http://127.0.0.1:8800/#bank?domain=networking&tag=ingress&diff=hard&mixed=1` is bookmarkable;
`#q04` still opens a question directly.

## Dashboard

```bash
./kp dashboard --port 8800     # then open http://127.0.0.1:8800/
```

A zero-dependency web UI (Python stdlib server, one HTML file, bound to 127.0.0.1 only).

- **Terminal**: a shell is always docked under every question. The dropdown next to the dock position picks the type:
  macOS zsh (default, your own shell) or Linux bash (exam). Switching starts a new session and the choice is
  remembered. Copy with Ctrl+Shift+C and paste with Ctrl+Shift+V, as in the exam. The Linux terminal is an exam-like
  Debian container (bash, the `k` alias, vim without personal settings, helm, docker), built on first use. It only
  knows the practice cluster, and `course/` has the same path as on your Mac. Each session is a clean host: aliases,
  `~/.vimrc` and the namespace you set are gone, only files in `course/` stay. The terminal is shown for every question
  in Practice and Exam, in a drag-resizable panel, so you can read and solve side by side. Dock it
  at the bottom, top, left or right with the dock dropdown in its header (remembered per browser). The
  session is kept while you visit Bank or Progress; use New session for a fresh shell. Nothing is changed for
  you: no context or namespace switching. A yellow banner warns in the macOS terminal whenever your current kubectl
  context is not `kind-ckad`. Start with `./kp dashboard --no-terminal` to disable the shell endpoint entirely.
  After pulling updates, restart `./kp dashboard`: the panel says so if the running server is out of date.
  Security: the server listens on 127.0.0.1 only; the WebSocket requires an exact `Host` and `Origin`
  (127.0.0.1 or localhost on the dashboard port) plus a random per-process token embedded in the page, at most
  4 sessions at once, and the shell and its container are removed when the tab disconnects. The Linux terminal can use
  Docker (some questions build images), so treat it like a shell on your own Mac, not like a sandbox.
- **Copy**: click any highlighted name in a task, hint or solution (namespace, Pod name, label, image, path) to copy it;
  the terminal gets the focus back so you can paste right away. Code blocks have a copy button.
- **Notes**: the 📝 button at the top right opens a small scratchpad for notes. It saves as you type to this
  browser's local storage and keeps the text across questions and reloads. It has Copy and Clear buttons; Esc closes it.
- **Bank** (default): browse and filter the whole question bank, see domain coverage, open any card in Practice.
- **Practice**: question list with topic, difficulty and status; per question the task, a
  course-files copy box and an "Open in terminal" button, Set up / Submit for grading / Hint / Show solution (counted as assisted, unless you already passed it since the last Set up: then it becomes Review solution and is not counted) / Reset, a live
  job log, per-check results and attempt history.
- **Exam**: pick a set from `exams/*.txt` (missing question ids are skipped), start it (sets up all
  questions, countdown in the top bar), then Submit exam (auto-submits at 0:00). Hints, solutions and
  per-question grading are off. The result table uses a 66% pass line.
  Use Previous / Next to move through the questions, Flag for review to mark one to come back to (Submit
  reminds you of open flags), and Save to keep a question in your saved list (Bank, Status: saved).
- **Exam reports**: every submitted exam is kept under Exam, "Your past exams" (and in Progress). Open one to see
  where the points went, your score per domain and, per question: each failed check with what the grader found,
  your own answer (the objects and files you created or changed, as a diff), and the reference solution. Reports are
  stored in `data/exams/` and still work after the namespaces are deleted.
- **Cluster**: pods and memory per question and per Docker container, with buttons to delete the namespaces of one
  question or of all of them. Course files, scores and reports are kept. On the command line: `./kp usage` and
  `./kp cleanup [q03 ...]`.
- **Scores**: Bank, Exam and Progress always use your best score per question (and per exam), so a bad retry never
  lowers your progress. Every attempt is still listed in the attempt and exam history.
- **Progress**: domain breakdown, topics weakest first, untried topics and exam history. Ask Claude to run the
  `ckad-trainer` skill to generate drills for your weak topics.


## The `ckad-trainer` skill

`.claude/skills/ckad-trainer/` teaches Claude Code to extend the simulator. Ask Claude, for example:

- "make me 5 new questions on NetworkPolicy and Ingress" (researches kubernetes.io docs and the CKAD
  curriculum, writes questions in the house format, proves each with `./kp selftest`)
- "drill my weak spots" (reads `./kp stats`, then writes targeted questions)
- "review my attempt on a07" (explains what the verifier marked wrong)

Question format and authoring rules: `.claude/skills/ckad-trainer/references/authoring.md`.

## Question layout

```
questions/<id>-<slug>/
  question.md    frontmatter (id, title, topic, difficulty, points, namespaces, cleanup) + Task, Hints, Solution
  setup.sh       builds the starting state (bash, sources engine/lib.sh)
  verify.py      weighted checks via engine/kcheck.py, prints a KP_RESULT line
  solution.sh    reference solution
  reset.sh       optional extra teardown
```

`./kp selftest [ids]` proves every verifier: it must fail on a fresh setup and reach 100% after
`solution.sh`. Attempts are stored in `data/attempts.jsonl` (gitignored).

## Notes

- q19 needs host port 30180 free. Some questions read the `endpoints` API, which prints a deprecation
  warning on Kubernetes 1.33+.
- Helm 4 has no `helm ls -a`: plain `helm ls` already lists every status.
- `./kp cluster down` stops the cluster containers, and they stay stopped when Docker or your Mac restarts
  until you run `./kp cluster up`; `./kp cluster delete` removes them.
