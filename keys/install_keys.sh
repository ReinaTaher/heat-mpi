#!/usr/bin/env bash
# Install every team public key (keys/*.pub) into ~/.ssh/authorized_keys of user mpi.
# Run on each VM after `git pull`. Public keys are not secret.
set -e
cd "$(dirname "$0")"
mkdir -p ~/.ssh && chmod 700 ~/.ssh
cat *.pub > ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
echo "installed $(wc -l < ~/.ssh/authorized_keys) key(s): $(awk '{print $3}' ~/.ssh/authorized_keys | xargs)"
