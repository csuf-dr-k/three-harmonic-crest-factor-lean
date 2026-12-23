#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
export PATH="$HOME/.elan/bin:$PATH"
export LC_ALL=C
mode=
host_flag=()
for arg in "$@"; do
    case "$arg" in
        --offline) mode=$arg ;;
        --record-verifier-host) host_flag=("$arg") ;;
        *) printf 'Usage: bash verify.sh [--offline] [--record-verifier-host]\n' >&2; exit 2 ;;
    esac
done
sha256sum --strict --quiet -c SHA256SUMS
mkdir -p verification-run
out=$(mktemp -d verification-run/run-XXXXXXXX)
log="$out/verification.log"
exec > >(tee "$log") 2>&1
if [[ "$mode" != --offline ]]; then
    lake exe cache get
fi
python3 scripts/verify_targets.py deps --manifest lake-manifest.json --json "$out/dependencies.json"
lake env lean --version | tee "$out/lean-version.txt"
if [[ -f Research/Claim/certificates.json ]]; then
    python3 scripts/certificates.py reproduce Research/Claim/certificates.json
fi
python3 scripts/verify_targets.py build --targets verification/targets.json
python3 scripts/verify_targets.py audit --targets verification/targets.json --out "$out"
python3 scripts/check_reproduction.py "$out" "$mode" "${host_flag[@]}"
sha256sum --strict --quiet -c SHA256SUMS
printf 'PASS: all authoritative statements and axioms reproduced. Results in %s\n' "$out"
