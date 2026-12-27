source "$KP_ROOT/engine/lib.sh"
k -n b17-reports create sa report-reader
k -n b17-reports create role pod-reader --verb=get,list,watch --resource=pods
k -n b17-reports create rolebinding report-reader --role=pod-reader --serviceaccount=b17-reports:report-reader
k -n b17-reports set serviceaccount deploy reporter report-reader
k -n b17-reports rollout status deploy reporter --timeout=90s
