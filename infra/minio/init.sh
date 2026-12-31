#!/bin/sh
set -eu

attempt=0
until mc alias set local http://minio:9000 siteproof siteproof-local-only; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        echo "MinIO did not become ready" >&2
        exit 1
    fi
    sleep 2
done

mc mb --ignore-existing local/siteproof-evidence
mc version enable local/siteproof-evidence
