source "$KP_ROOT/engine/lib.sh"
mkns m02-inv
helm repo add kp http://localhost:8879 --force-update >/dev/null
helm repo update kp >/dev/null
