#!/usr/bin/env bash
# Run an isolated native test session without inherited privilege. Glycin's
# bubblewrap loader rejects non-root processes carrying ambient capabilities.
# Do not disable loader sandboxing, modify system policy or change file caps.
set -euo pipefail

if [[ $# -eq 0 || $(id -u) -eq 0 ]]; then
    echo 'Native acceptance requires a non-root account and a command.' >&2
    exit 2
fi
if ! command -v setpriv >/dev/null; then
    echo 'Native acceptance requires util-linux setpriv.' >&2
    exit 2
fi
exec setpriv --inh-caps=-all --ambient-caps=-all --no-new-privs \
    bash --noprofile --norc -c '
        set -euo pipefail
        if ! awk "
            /^(CapInh|CapPrm|CapEff|CapAmb):/ {
                caps++; if (\$2 !~ /^0+$/) bad = 1
            }
            /^NoNewPrivs:/ { nnp = (\$2 == 1) }
            END { exit !(caps == 4 && !bad && nnp) }
        " /proc/self/status; then
            echo "Native test privilege drop could not be verified." >&2
            exit 2
        fi
        exec "$@"
    ' native-test "$@"
