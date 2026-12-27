# Installation help

[Back to the README](../README.md). The install steps for macOS, Linux and Windows are [there](../README.md#install).

## Requirements

- Docker, running, with about 4 GB of memory.
- Python 3.10 or later. There are no Python packages to install.
- git, kind, kubectl, and Helm 3 or 4. Use a recent kind, because the cluster runs Kubernetes 1.37.
- Free ports: 5001 (image registry), 8800 (dashboard), 8879 (Helm charts), 30180 and 30280 (Services).

## What `./kp cluster up` does

It creates a kind cluster named `ckad` with 3 nodes, a local image registry and a small Helm chart server, and loads the
images that the questions use. It also selects the `kind-ckad` context for kubectl. Your other clusters are not changed.

## The Linux terminal

"Linux bash (exam)" in the dashboard is a container that needs host networking.

- **Docker Desktop (macOS, Windows):** use version 4.34 or later, sign in, and turn on
  Settings > Resources > Network > Enable host networking.
- **Docker Engine (Linux):** nothing to do.

Without it, use your own shell in the terminal dropdown.

## Common problems

| Problem | What to do |
|---|---|
| `Docker is not running` | Start Docker. On Linux, also check that `docker ps` works without `sudo`. |
| A port is already in use | Stop the other program. For the dashboard you can use `./kp dashboard --port 8801`. |
| kubectl talks to another cluster | `kubectl config use-context kind-ckad` |
| Linux: nodes do not start, "too many open files" | `sudo sysctl fs.inotify.max_user_watches=524288 fs.inotify.max_user_instances=512`, then `./kp cluster delete` and `./kp cluster up` |
| Windows: files are slow or scripts fail | Clone into your Ubuntu home folder, not under `/mnt/c`. |
| The cluster is slow or Pods stay Pending | Give Docker more memory, or free some on the dashboard's Cluster page. |

## Update and uninstall

```bash
git pull                 # update, then restart ./kp dashboard
./kp cluster delete      # remove the cluster, the registry and the chart server
```

Your answers are in `course/` and your scores in `data/`. Delete the `kube-play` folder to remove them too.
