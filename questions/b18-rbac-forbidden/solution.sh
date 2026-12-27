source "$KP_ROOT/engine/lib.sh"
k -n b18-catalog patch role service-lister --type=json -p '[{"op":"replace","path":"/rules/0/resources","value":["services"]}]'
k -n b18-catalog patch rolebinding catalog --type=json -p '[{"op":"replace","path":"/subjects/0/namespace","value":"b18-catalog"}]'
