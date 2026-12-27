# The class keeps volumes (Retain), so remove the ones that were created for claims of this question.
# Only PersistentVolumes whose claimRef is in q13-darkroom are touched.
kc() { kubectl --context "${KCTX:-kind-ckad}" "$@"; }
volumes() {
  kc get pv -o jsonpath='{range .items[?(@.spec.claimRef.namespace=="q13-darkroom")]}{.metadata.name}{"\n"}{end}'
}
found=$(volumes)
[ -n "$found" ] || exit 0
# with policy Delete the provisioner removes the volume and its directory once the claim is gone
for pv in $found; do
  kc patch pv "$pv" -p '{"spec":{"persistentVolumeReclaimPolicy":"Delete"}}'
done
kc delete ns q13-darkroom --ignore-not-found --timeout=90s
for _ in $(seq 1 30); do
  [ -n "$(volumes)" ] || exit 0
  sleep 2
done
for pv in $(volumes); do
  kc delete pv "$pv" --ignore-not-found --wait=false
done
