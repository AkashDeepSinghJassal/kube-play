#!/bin/bash
# Private, writable copy of the kubeconfig: namespace changes stay in this terminal session.
mkdir -p ~/.kube && sudo cat /run/kubeconfig > ~/.kube/config && chmod 600 ~/.kube/config
helm repo add kp http://localhost:8879 --force-update >/dev/null 2>&1 || true
printf '\033]777;kp-ready\007'   # tells engine/term.py to pass on what was typed while starting
exec bash
