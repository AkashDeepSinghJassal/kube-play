# kube-play

Practise for the CKAD exam on your own computer: a real Kubernetes cluster, 73 hands-on questions with automatic
grading, and two timed exam simulations. Free, local, no cloud account.

![Solving a question in kube-play](docs/images/demo.gif)

*Finding and fixing a broken Service in 30 seconds ([sharper video](docs/images/demo.mp4)).*

## Run it

You need Docker (running, with about 4 GB of memory), git, Python 3.10+, kind, kubectl and Helm.
On a Mac with Homebrew:

```bash
brew install git python kind kubectl helm
git clone https://github.com/AkashDeepSinghJassal/kube-play.git
cd kube-play
./kp cluster up      # creates the cluster; the first time takes a few minutes
./kp dashboard       # then open http://127.0.0.1:8800
```

Pick a question, click **Set up**, solve it in the terminal, click **Submit for grading**.
When you are done, `./kp cluster down` stops the cluster and `./kp cluster delete` removes it.

## What you get

**Two exam simulations.** 20 questions and 120 minutes each, with a countdown, flags for review, and no hints or
grading until you submit. Simulation 1 covers the core topics, Simulation 2 is harder. There is also a 40-minute RBAC drill.

![A timed exam with the terminal under the question](docs/images/exam.png)

**A report after every exam.** Your score against a 66% pass line, your weakest domains and, for each question, what
failed, what you changed and the reference solution.

![The report after an exam](docs/images/report.png)

**A question bank.** All five CKAD domains, with filters for domain, topic, difficulty and status, or a random pick.

![The question bank](docs/images/bank.png)

**Real grading.** kube-play checks what you built in the cluster, so any correct way counts, and you get points for the
parts that work. Hints and solutions are there when you need them.

**A terminal next to every question.** Dock it on any side and choose the type:

| Type | What it is |
|---|---|
| Your own shell (default) | Your aliases and settings, for example zsh on a Mac |
| Linux bash (exam) | A clean, exam-like Linux machine with the `k` alias, vim, and Ctrl+Shift+C / Ctrl+Shift+V to copy and paste |

The Linux terminal needs host networking. In Docker Desktop 4.34 or later, sign in and turn on
Settings > Resources > Network > Enable host networking.

**Progress.** Your best score per question, your weakest topics first, and your exam history.

![Progress by domain and topic](docs/images/progress.png)

**Small helpers.** Click a name in a task to copy it, save questions for later, keep notes, and use the Cluster page to
see memory use and clean up.

**Make your own questions.** With [Claude Code](https://claude.com/claude-code), the included `ckad-trainer` skill
writes new questions, tests them and drills your weak topics.

## Your progress stays yours

Everyone starts from zero. Your answers (`course/`) and your scores (`data/`) stay on your computer: git ignores both
folders, and an automatic check fails if they are ever committed.

## Good to know

- The ports 5001, 8800, 8879, 30180 and 30280 must be free.
- The dashboard only listens on your own computer. Its terminal is a real shell, so treat it like one.
- Tested on macOS with Docker Desktop. Linux and Windows (WSL 2) are untested, so reports are welcome.
- Everything also works from the command line: `./kp list`, `./kp setup q18`, `./kp check q18`.
  See the [reference](docs/reference.md) for all commands, the question format and the details.

## License

[MIT](LICENSE). The bundled terminal library xterm.js has its own MIT license in `engine/web/vendor/`.

kube-play is an independent project, not affiliated with or endorsed by the CNCF, the Linux Foundation or killer.sh.
