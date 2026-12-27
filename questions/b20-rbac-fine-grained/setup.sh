source "$KP_ROOT/engine/lib.sh"
mkns b20-vault
k -n b20-vault create sa rotator
k -n b20-vault create secret generic db-cred --from-literal=password=old-pass
k -n b20-vault create secret generic api-key --from-literal=key=do-not-touch
k -n b20-vault create role everything --verb='*' --resource=secrets,pods,deployments.apps,deployments.apps/scale
k -n b20-vault create rolebinding rotator --role=everything --serviceaccount=b20-vault:rotator
k -n b20-vault create deploy db-client --image=busybox:1.36 -- sleep 1d
wait_deploy b20-vault db-client
