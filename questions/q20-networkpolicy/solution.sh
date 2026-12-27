source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ledger-in
  namespace: q20-market
spec:
  podSelector:
    matchLabels:
      app: ledger
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: pricing
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: q20-office
      podSelector:
        matchLabels:
          role: auditor
    ports:
    - protocol: TCP
      port: 80
Y
