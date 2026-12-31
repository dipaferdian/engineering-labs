#!/usr/bin/env bash
# Local lab only. Never trust this CA in a production environment.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
umask 077
for file in root-ca.key root-ca.crt root-ca.srl server.key server.csr server.crt; do
  if [[ -e "$file" ]]; then
    printf 'Refusing to overwrite %s\n' "$file" >&2
    exit 1
  fi
done
openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 30 \
  -subj '/CN=Engineering Labs Local CA' \
  -addext 'basicConstraints=critical,CA:TRUE' \
  -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -keyout root-ca.key -out root-ca.crt
openssl req -new -newkey rsa:2048 -nodes -sha256 \
  -subj '/CN=tls.lab.test' -keyout server.key -out server.csr
openssl x509 -req -in server.csr -CA root-ca.crt -CAkey root-ca.key \
  -CAcreateserial -days 30 -sha256 -extfile server.ext -out server.crt
openssl verify -CAfile root-ca.crt -verify_hostname tls.lab.test server.crt
