#!/bin/bash
# registry-cleanup.sh - delete old SHA tags from the private registry.
# Keeps: "latest" and version tags like 1.0 / 1.1 / 1.2.
# After this, run garbage-collect to actually free the disk space.
REG="https://registry.yangshengkai.com"
USER_NAME="sk"

read -s -p "Registry password for $USER_NAME: " PASS
echo
AUTH="$USER_NAME:$PASS"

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
echo "Tag cleanup done. Now stop the registry and run garbage-collect."
