---
id: b06
title: kubectl debug and events
topics: troubleshooting, debugging, logging
difficulty: hard
weight: 8
minutes: 10
namespaces: b06-debug
source: https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/
---
## Task
Namespace `b06-debug` has three Pods: `web` (healthy nginx), `crashy` (crash-looping) and `badimg` (not starting).

1. Add an **ephemeral container** named `dbg` (image `busybox:1.36`, `--target=web`) to the running Pod `web`. It must run `wget -qO- localhost:80`. Save the logs of container `dbg` to `{{COURSE}}/dbg.txt`. Pod `web` must not be restarted or recreated.
2. Create a **debug copy** of Pod `crashy` named `crashy-dbg` in which the container `crashy` runs `sleep 3600` instead of its own command. The copy must be Running. Leave the original `crashy` Pod as it is.
3. Find out why `badimg` does not start. Save the message of its **Warning** event about the image pull (the `Failed to pull image ...` message) to `{{COURSE}}/event.txt`.
4. Fix `badimg` so that it is Running with image `nginx:1.27-alpine`.

## Hints
- `k debug -h` shows `-c`, `--image`, `--target`, `--copy-to` and `--container`.
- Ephemeral container logs: `k logs web -c dbg`.
- `k get events -n b06-debug --field-selector involvedObject.name=badimg` or the Events at the end of `k describe pod badimg`.
- `k set image pod/badimg ...` works on a Pod, because the image is one of the few mutable Pod fields.

## Solution
```bash
k -n b06-debug debug web -c dbg --image=busybox:1.36 --target=web -- wget -qO- localhost:80
sleep 3
k -n b06-debug logs web -c dbg > {{COURSE}}/dbg.txt

k -n b06-debug debug crashy --copy-to=crashy-dbg --container=crashy -- sleep 3600

k -n b06-debug get events --field-selector involvedObject.name=badimg,type=Warning \
  -o jsonpath='{.items[?(@.reason=="Failed")].message}' > {{COURSE}}/event.txt
k -n b06-debug set image pod/badimg badimg=nginx:1.27-alpine
```
