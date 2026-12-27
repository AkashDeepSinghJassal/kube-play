source "$KP_ROOT/engine/lib.sh"
mkns q04-library
H() { helm --kube-context "$KCTX" -n q04-library "$@"; }
helm repo add kp http://localhost:8879 --force-update >/dev/null
helm repo update kp >/dev/null
H install catalog kp/webapp --version 1.1.0 --set replicaCount=2 --set podLabels.desk=main
H install loans   kp/webapp --version 1.2.0 --set image.tag=1.27-alpine --set service.port=8081
H install returns kp/webapp --version 1.0.0 --set image.tag=1.26-alpine --set replicaCount=2 --set podLabels.desk=returns
H ls
