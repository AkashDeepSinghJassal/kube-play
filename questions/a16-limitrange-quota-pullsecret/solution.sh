source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: v1
kind: LimitRange
metadata:
  name: defaults
  namespace: a16-quota
spec:
  limits:
  - type: Container
    defaultRequest: {cpu: 50m, memory: 32Mi}
    default: {cpu: 100m, memory: 64Mi}
Y
k -n a16-quota create quota cap --hard=pods=4,requests.cpu=400m,requests.memory=256Mi,limits.cpu=800m,limits.memory=512Mi
k -n a16-quota scale deploy hungry --replicas=3
k -n a16-quota rollout restart deploy hungry
k -n a16-quota rollout status deploy hungry --timeout=120s
k -n a16-quota create secret docker-registry regcred --docker-server=registry.example.com \
  --docker-username=deploy --docker-password='S3cr3t-pull' --docker-email=deploy@example.com
k -n a16-quota patch sa default -p '{"imagePullSecrets":[{"name":"regcred"}]}'
