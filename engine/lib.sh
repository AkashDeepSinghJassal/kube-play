# Shared helpers for questions/*/setup.sh and solution.sh. Source with:
#   source "$KP_ROOT/engine/lib.sh"
set -euo pipefail

: "${KCTX:=kind-ckad}"
: "${LABEL_KEY:=kube-play/question}"
: "${COURSE_DIR:?COURSE_DIR not set}"
: "${QID:?QID not set}"

k() { kubectl --context "$KCTX" "$@"; }

# mkns ns1 ns2 ... : create namespaces labelled with the owning question (for reset)
mkns() {
  for n in "$@"; do
    k create ns "$n" --dry-run=client -o yaml | k apply -f - >/dev/null
    k label ns "$n" "$LABEL_KEY=$QID" --overwrite >/dev/null
    echo "namespace/$n ready"
  done
}

# apply YAML from stdin
kapply() { k apply -f - ; }

# label a cluster-scoped object so reset can find it: own pv/foo
own() { k label "$@" "$LABEL_KEY=$QID" --overwrite >/dev/null; }

wait_deploy() { # ns name [timeout]
  k -n "$1" rollout status deploy/"$2" --timeout="${3:-120s}"
}

wait_pod() { # ns name [timeout]
  k -n "$1" wait pod/"$2" --for=condition=Ready --timeout="${3:-120s}"
}

course() { mkdir -p "$COURSE_DIR/$(dirname "$1")"; cat > "$COURSE_DIR/$1"; }

log() { echo "• $*"; }
