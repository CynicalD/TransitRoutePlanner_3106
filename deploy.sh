#!/usr/bin/env bash
# Deploys the collector stack. The key comes from .env so it never lands in samconfig.toml or git.
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
sam deploy \
  --stack-name oc-transit-collector \
  --resolve-s3 \
  --capabilities CAPABILITY_IAM \
  --no-confirm-changeset \
  --parameter-overrides "OcKey=$OCPRIMARYKEY"
