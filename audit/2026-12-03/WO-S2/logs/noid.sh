#!/bin/sh
# Run a command with no git identity: HOME emptied, identity env vars removed,
# system config ignored. GIT_CONFIG_COUNT/KEY/VALUE are left as the sandbox set them.
exec env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_COMMITTER_NAME -u GIT_COMMITTER_EMAIL \
  -u EMAIL HOME=/tmp/empty XDG_CONFIG_HOME=/tmp/empty GIT_CONFIG_NOSYSTEM=1 "$@"
