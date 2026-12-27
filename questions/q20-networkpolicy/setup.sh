source "$KP_ROOT/engine/lib.sh"
mkns q20-market q20-office
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kiosk
  namespace: q20-market
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kiosk
  template:
    metadata:
      labels:
        app: kiosk
    spec:
      containers:
      - name: kiosk
        image: nginx:1.27-alpine
---
apiVersion: v1
kind: Service
metadata:
  name: kiosk
  namespace: q20-market
spec:
  type: ClusterIP
  selector:
    app: kiosk
  ports:
  - port: 80
    targetPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pricing
  namespace: q20-market
spec:
  replicas: 1
  selector:
    matchLabels:
      app: pricing
  template:
    metadata:
      labels:
        app: pricing
    spec:
      containers:
      - name: pricing
        image: nginx:1.27-alpine
---
apiVersion: v1
kind: Service
metadata:
  name: pricing
  namespace: q20-market
spec:
  type: ClusterIP
  selector:
    app: pricing
  ports:
  - port: 9090
    targetPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ledger
  namespace: q20-market
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ledger
  template:
    metadata:
      labels:
        app: ledger
    spec:
      containers:
      - name: ledger
        image: nginx:1.27-alpine
---
apiVersion: v1
kind: Service
metadata:
  name: ledger
  namespace: q20-market
spec:
  type: ClusterIP
  selector:
    app: ledger
  ports:
  - port: 6000
    targetPort: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: auditor
  namespace: q20-office
  labels:
    role: auditor
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: auditor
    image: busybox:1.36
    command: ["sleep", "1d"]
---
apiVersion: v1
kind: Pod
metadata:
  name: visitor
  namespace: q20-office
  labels:
    role: visitor
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: visitor
    image: busybox:1.36
    command: ["sleep", "1d"]
---
apiVersion: v1
kind: Pod
metadata:
  name: trainee
  namespace: q20-market
  labels:
    role: auditor
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: trainee
    image: busybox:1.36
    command: ["sleep", "1d"]
Y
for d in kiosk pricing ledger; do wait_deploy q20-market $d; done
wait_pod q20-market trainee
wait_pod q20-office auditor
wait_pod q20-office visitor
