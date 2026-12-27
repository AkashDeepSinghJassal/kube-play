source "$KP_ROOT/engine/lib.sh"
mkns b17-reports
k -n b17-reports create deploy reporter --image=busybox:1.36 -- sleep 1d
wait_deploy b17-reports reporter
