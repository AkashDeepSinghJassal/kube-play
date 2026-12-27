source "$KP_ROOT/engine/lib.sh"
mkns b19-ci
mkns b19-dev
mkns b19-prod
k -n b19-ci create sa pipeline
