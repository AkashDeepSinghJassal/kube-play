source "$KP_ROOT/engine/lib.sh"
mkns q14-post
kapply <<'Y'
apiVersion: v1
kind: Secret
metadata:
  name: smtp-login
  namespace: q14-post
stringData:
  SMTP_USER: robot
  SMTP_PASSWORD: old-Sparrow-12
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: mail-settings
  namespace: q14-post
data:
  SMTP_HOST: smtp.post.example
  SMTP_PORT: "587"
  MAIL_FROM: parcels@post.example
  API_TOKEN: tok-7Qm2-Lx9-post
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mailer
  namespace: q14-post
spec:
  replicas: 2
  selector:
    matchLabels:
      app: mailer
  template:
    metadata:
      labels:
        app: mailer
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: mailer
        image: busybox:1.36
        command: ["sleep", "1d"]
        envFrom:
        - configMapRef:
            name: mail-settings
        - secretRef:
            name: smtp-login
Y
# no trailing newline: the file holds the password and nothing else
printf '%s' 'new-Falcon-58x' | course new-password.txt
wait_deploy q14-post mailer
