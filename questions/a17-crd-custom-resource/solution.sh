source "$KP_ROOT/engine/lib.sh"
course backup-crd.yaml <<'Y'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: backups.a17.example.com
spec:
  group: a17.example.com
  scope: Namespaced
  names: {kind: Backup, plural: backups, singular: backup, shortNames: [bk]}
  versions:
  - name: v1
    served: true
    storage: true
    additionalPrinterColumns:
    - {name: Source, type: string, jsonPath: .spec.source}
    - {name: Retention, type: integer, jsonPath: .spec.retentionDays}
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            required: [source]
            properties:
              source: {type: string}
              retentionDays: {type: integer, minimum: 1, default: 7}
Y
k apply -f "$COURSE_DIR/backup-crd.yaml"
k wait --for=condition=Established crd/backups.a17.example.com --timeout=60s
sleep 2
kapply <<'Y'
apiVersion: a17.example.com/v1
kind: Backup
metadata: {name: nightly, namespace: a17-crd}
spec: {source: pvc/data}
Y
k apply -f - 2> "$COURSE_DIR/error.txt" <<'Y' || true
apiVersion: a17.example.com/v1
kind: Backup
metadata: {name: broken, namespace: a17-crd}
spec: {source: pvc/data, retentionDays: 0}
Y
k get crd -o name | grep a17.example.com | sed 's|.*/||' | sort > "$COURSE_DIR/crds.txt"
k explain backup.spec.retentionDays > "$COURSE_DIR/explain.txt"
