#!/bin/bash
# registry-cleanup.sh v4.1 - delete old SHA tags from the private registry, then garbage-collect.
# Keeps: "latest" and version tags like 1.0 / 1.1 / 1.2.
# v4 (project 30): unattended-friendly. Password comes from $REGISTRY_PASSWORD,
# or REGISTRY_PASSWORD in ./.env, or an interactive prompt (in that order).
# Garbage-collect runs automatically at the end, so cron can run the whole job.
set -u
cd "$(dirname "$0")"

REG="https://registry.yangshengkai.com"
USER_NAME="sk"
VOLUME="cloud-project-01_registry_data"

PASS="${REGISTRY_PASSWORD:-}"
if [ -z "$PASS" ] && [ -f .env ]; then
  PASS=$(grep -E '^REGISTRY_PASSWORD=' .env | tail -1 | cut -d= -f2-)
fi
if [ -z "$PASS" ]; then
  if [ -t 0 ]; then
    read -s -p "Registry password for $USER_NAME: " PASS
    echo
  else
    echo "ERROR: no registry password available (set REGISTRY_PASSWORD in .env)" >&2
    exit 1
  fi
fi
AUTH="$USER_NAME:$PASS"

echo "=== registry cleanup $(date '+%F %T') ==="
echo "size before: $(sudo -n du -sh /var/lib/docker/volumes/${VOLUME}/_data 2>/dev/null | cut -f1)"

ACCEPT="application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json"

digest_of() {
  curl -s -I -u "$AUTH" -H "Accept: $ACCEPT" "$REG/v2/$1/manifests/$2" | grep -i '^docker-content-digest:' | awk '{print $2}' | tr -d '\r'
}

for REPO in ysk-blog ysk-guestbook ysk-nav ysk-rag; do
  echo "== $REPO"
  LATEST_DIGEST=$(digest_of "$REPO" latest)
  echo "  latest digest: $LATEST_DIGEST (protected)"
  TAGS=$(curl -s -u "$AUTH" "$REG/v2/$REPO/tags/list" | python3 -c "import sys,json; print('\n'.join(json.load(sys.stdin).get('tags') or []))")
  for TAG in $TAGS; do
    if [ "$TAG" = "latest" ] || echo "$TAG" | grep -Eq '^[0-9]+\.[0-9]+$'; then
      echo "  keep  $TAG"
    else
      DIGEST=$(digest_of "$REPO" "$TAG")
      if [ -n "$DIGEST" ] && [ "$DIGEST" = "$LATEST_DIGEST" ]; then
        echo "  keep  $TAG (same digest as latest)"
        continue
      fi
      if [ -n "$DIGEST" ]; then
        CODE=$(curl -s -o /dev/null -w '%{http_code}' -X DELETE -u "$AUTH" "$REG/v2/$REPO/manifests/$DIGEST")
        echo "  delete $TAG ($DIGEST) -> HTTP $CODE"
      else
        echo "  !! no digest found for $TAG, skipped"
      fi
    fi
  done
done

echo "--- garbage-collect ---"
touch .deploy-pause
docker compose stop registry
docker run --rm -v ${VOLUME}:/var/lib/registry registry:2 garbage-collect --delete-untagged /etc/docker/registry/config.yml
docker compose start registry
rm -f .deploy-pause
echo "size after: $(sudo -n du -sh /var/lib/docker/volumes/${VOLUME}/_data 2>/dev/null | cut -f1)"
echo "=== done $(date '+%F %T') ==="
