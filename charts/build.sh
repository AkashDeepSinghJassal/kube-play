#!/usr/bin/env bash
# Package practice charts into charts/repo (several versions of webapp) and index them.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p repo && rm -rf repo/*   # keep the folder itself: the running kp-charts container has it mounted
tmp=$(mktemp -d)
for v in 1.0.0 1.1.0 1.2.0; do
  rm -rf "$tmp/webapp" && cp -r src/webapp "$tmp/webapp"
  sed -i.bak "s/^version: .*/version: $v/" "$tmp/webapp/Chart.yaml"
  helm package "$tmp/webapp" -d repo >/dev/null
done
helm package src/httpd-site -d repo >/dev/null
helm repo index repo --url http://localhost:8879
rm -rf "$tmp"
ls repo
