# Features

[Back to the README](../README.md) · [Demo video (39 seconds)](images/demo.mp4)

- [Exam simulations](#exam-simulations)
- [Exam report](#exam-report)
- [Question bank and practice](#question-bank-and-practice)
- [Terminal](#terminal)
- [Progress](#progress)
- [Small helpers](#small-helpers)
- [Your own questions](#your-own-questions)

## Exam simulations

Two simulations with 20 questions and 120 minutes each. Simulation 1 covers the core topics, Simulation 2 is harder.
There is a countdown, and you can flag a question and come back to it. Hints, solutions and grading are off until you
submit. At 0:00 the exam is submitted for you.

![A timed exam with the terminal under the question](images/exam.png)

## Exam report

Every exam is kept, with your score against a 66% pass line and your score per domain. For each question you see what
failed, what you changed and the reference solution.

![The report after an exam](images/report.png)

## Question bank and practice

73 questions from all five CKAD domains. Filter them by domain, topic, level or status, search, or let kube-play pick one.
In practice mode you can take hints, look at the solution, save a question for later and try as often as you like. You get
points for the parts that work.

![The question bank](images/bank.png)

## Terminal

There is a terminal next to every question. Dock it on any side and choose the type:

| Type | What it is |
|---|---|
| Your own shell (default) | Your aliases and settings, for example zsh on a Mac |
| Linux bash (exam) | A clean Linux machine with the `k` alias, vim, and Ctrl+Shift+C / Ctrl+Shift+V to copy and paste |

The Linux type needs one setting in Docker Desktop, see [installation help](install.md#the-linux-terminal).

## Progress

Your best score counts, so a bad retry never lowers it. You see your average per domain, your weakest topics first and your
exam history. Everyone starts from zero, and your answers and scores stay on your computer.

![Progress by domain and topic](images/progress.png)

## Small helpers

- Click a name in a task to copy it.
- Keep notes with the button at the top right.
- Use the Cluster page to see how much memory each question uses, and to clean up.

## Your own questions

With [Claude Code](https://claude.com/claude-code), the included `ckad-trainer` skill writes new questions, tests them and
targets your weak topics. You can also [write them by hand](../.claude/skills/ckad-trainer/references/authoring.md).
