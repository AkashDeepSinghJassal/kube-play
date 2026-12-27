source "$KP_ROOT/engine/lib.sh"
k -n q14-post patch secret smtp-login -p "{\"stringData\":{\"SMTP_PASSWORD\":\"$(cat "$COURSE_DIR/new-password.txt")\"}}"
k -n q14-post patch secret smtp-login -p '{"stringData":{"API_TOKEN":"tok-7Qm2-Lx9-post"}}'
k -n q14-post patch cm mail-settings --type=json -p '[{"op":"remove","path":"/data/API_TOKEN"}]'
k -n q14-post rollout restart deploy mailer
wait_deploy q14-post mailer
