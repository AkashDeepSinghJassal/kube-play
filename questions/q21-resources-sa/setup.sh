source "$KP_ROOT/engine/lib.sh"
mkns q21-render
k -n q21-render create sa render-sa
k -n q21-render create quota render-budget --hard=limits.memory=256Mi,requests.cpu=200m
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pdf-render
  namespace: q21-render
spec:
  replicas: 4
  strategy:
    type: Recreate
  selector:
    matchLabels:
      app: pdf-render
  template:
    metadata:
      labels:
        app: pdf-render
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: renderer
        image: nginx:1.27-alpine
Y
