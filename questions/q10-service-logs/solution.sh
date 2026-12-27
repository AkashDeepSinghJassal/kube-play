source "$KP_ROOT/engine/lib.sh"
k -n q10-cafe patch svc menu --type=merge -p '{"spec":{"ports":[{"name":"web","port":80,"targetPort":80},{"name":"specials","port":8600,"targetPort":8080}]}}'
k -n q10-cafe logs menu | grep ' 404 ' | head -n 1 | sed -E 's/.*"GET ([^ ]+) .*/\1/' > "$COURSE_DIR/missing-page.txt"
