# kube-play

Practise for the CKAD exam on your own computer: a real Kubernetes cluster, 73 hands-on questions with automatic
grading, and two timed exam simulations. Free, local, no cloud account.

![Solving a question in kube-play](docs/images/demo.gif)

## Contents

- [Features](#features)
- [Install](#install): [macOS](#macos), [Linux](#linux), [Windows](#windows)
- [Use it](#use-it)
- [How it works](#how-it-works)
- [More documentation](#more-documentation)
- [Contributing](#contributing)

## Features

- **Two exam simulations:** 20 questions in 120 minutes each, with a report for every exam.
- **Question bank:** all five CKAD domains, with filters for domain, topic, level and status.
- **Real grading:** the result is checked in the cluster, so any correct way counts.
- **Terminal in the browser:** your own shell, or a clean, exam-like Linux machine.
- **Progress:** best score per question and your weakest topics first. It stays on your computer.

[See every feature with screenshots](docs/features.md)

## Install

You need Docker (with about 4 GB of memory), git, Python 3.10+, kind, kubectl and Helm.

### macOS

Install [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) and start it. Then, with
[Homebrew](https://brew.sh):

```bash
brew install git python kind kubectl helm
```

### Linux

Install [Docker Engine](https://docs.docker.com/engine/install/) and
[allow your user to run it](https://docs.docker.com/engine/install/linux-postinstall/). Then, on Debian or Ubuntu:

```bash
sudo apt-get update && sudo apt-get install -y git python3 curl ca-certificates openssl
ARCH=$(dpkg --print-architecture)
curl -fsSLo kind "https://github.com/kubernetes-sigs/kind/releases/latest/download/kind-linux-$ARCH"
curl -fsSLo kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/$ARCH/kubectl"
sudo install -m 755 kind kubectl /usr/local/bin/ && rm kind kubectl
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 | bash
```

### Windows

kube-play runs inside WSL 2 (Linux on Windows).

1. In PowerShell as administrator, run `wsl --install -d Ubuntu`, then restart if asked.
2. Install [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) and turn on
   Settings > Resources > WSL integration for Ubuntu.
3. Open Ubuntu and run the commands from [Linux](#linux), without installing Docker Engine. Do everything below in
   Ubuntu too.

### Start

The same on every system:

```bash
git clone https://github.com/AkashDeepSinghJassal/kube-play.git
cd kube-play
./kp cluster up      # creates the cluster; the first time takes a few minutes
./kp dashboard       # then open http://127.0.0.1:8800
```

Something not working? See [installation help](docs/install.md).

## Use it

1. Pick a question in **Bank**, or start a simulation in **Exam**.
2. Click **Set up**. kube-play creates the starting situation in the cluster.
3. Solve it in the terminal next to the task.
4. Click **Submit for grading** and see which checks passed.

```bash
./kp cluster down      # stop the cluster; "./kp cluster up" starts it again
./kp cluster delete    # remove it
```

Questions also work from the command line: `./kp list`, `./kp setup q18`, `./kp check q18`.

## How it works

| Folder | What is in it |
|---|---|
| `kp`, `engine/` | Command line, grading and the dashboard (Python standard library and one HTML page) |
| `questions/` | One folder per question: task, setup script, checks and solution |
| `exams/` | The two simulations, as lists of question ids |
| `cluster/`, `charts/` | The kind cluster, the Linux terminal image and the Helm charts used in questions |
| `course/`, `data/` | Your answers and your scores. Created on your computer and never committed |

## More documentation

| Document | Read it for |
|---|---|
| [Features](docs/features.md) | Screenshots of the exam, reports, question bank and progress |
| [Installation help](docs/install.md) | Ports, the Linux terminal, common problems, uninstalling |
| [Reference](docs/reference.md) | All commands, dashboard details and the question format |
| [Writing questions](.claude/skills/ckad-trainer/references/authoring.md) | Rules for adding your own questions |

## Contributing

Issues and pull requests are welcome. For a new question, run `./kp selftest <id>` first: it proves that the checks fail
before the solution and pass after it.

kube-play is developed and tested on macOS. The Linux and Windows steps have not been tested from start to finish yet, so
please [open an issue](https://github.com/AkashDeepSinghJassal/kube-play/issues) and tell us how it went.

## License

[MIT](LICENSE). The bundled terminal library xterm.js has its own MIT license in `engine/web/vendor/`.

kube-play is an independent project, not affiliated with or endorsed by the CNCF, the Linux Foundation or killer.sh.
