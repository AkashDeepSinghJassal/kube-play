source "$KP_ROOT/engine/lib.sh"
k create clusterrole b19-deployer --verb=get,list,create,patch --resource=deployments
k -n b19-dev create rolebinding pipeline --clusterrole=b19-deployer --serviceaccount=b19-ci:pipeline
k -n b19-prod create rolebinding pipeline --clusterrole=view --serviceaccount=b19-ci:pipeline
k -n b19-prod auth can-i create deployments --as=system:serviceaccount:b19-ci:pipeline > "$COURSE_DIR/prod-create" || true
