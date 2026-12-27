#!/usr/bin/env bash
# Stop (default) or delete (--delete) the practice cluster and helper containers.
set -uo pipefail
NAME=${KP_CLUSTER:-ckad}
if [ "${1:-}" = "--delete" ]; then
  kind delete cluster --name "$NAME"
  docker rm -f kind-registry kp-charts
else
  all="$(kind get nodes --name "$NAME") kind-registry kp-charts"
  # Without this, Docker starts them again the next time Docker Desktop opens (kind nodes exit with an error
  # code when stopped, which their "on-failure" policy treats as a crash). up.sh restores the policy.
  docker update --restart=no $all >/dev/null || echo "Warning: could not turn off auto-restart for every container."
  docker stop $all
  echo "Stopped, and it stays stopped when Docker restarts. Start again with ./kp cluster up"
fi
