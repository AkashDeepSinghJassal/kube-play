source "$KP_ROOT/engine/lib.sh"
mkns a12-rbac
k -n a12-rbac create sa deployer
k -n a12-rbac create rolebinding old --clusterrole=cluster-admin --serviceaccount=a12-rbac:deployer
