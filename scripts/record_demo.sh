#!/usr/bin/env bash
# Run scripts/record_demo.sh with the dev venv active, Chromium installed,
# port 8765 free and DejaVu Sans Mono available. No recording is uploaded.
# Install asciinema 2.4.0 and the pinned Linux x86-64 agg 1.6.0 in a temporary
# directory. If agg is unavailable, render the same cast with Pillow 11.3.0.
set -euo pipefail

# Show and execute the same literal shell command. Only style its real stdout.
show() {
    local command=$1 expected=$2 output status=0 line color
    printf '  \033[1;36m$\033[0m %s\n' "$command"
    sleep 1
    output=$(bash -o pipefail -c "$command") || status=$?
    if [[ $status != "$expected" || -z $output ]]; then
        printf 'Unexpected status %s or missing output\n%s\n' "$status" "$output" >&2
        exit 1
    fi
    while IFS= read -r line; do
        case "$line" in
            PASS*|"Integrity: OK") color='1;32' ;;
            FAIL*|"Verdict: FAIL") color='1;31' ;;
            *) color='33' ;;
        esac
        if [[ $line == *AC-* ]]; then
            printf '  \033[%sm%s\033[0m  %s\n' "$color" "${line%  *}" "${line##*  }"
        else
            printf '  \033[%sm%s\033[0m\n' "$color" "$line"
        fi
        sleep 0.4
    done <<< "$output"
}

if [[ ${1:-} == --session ]]; then
    printf '\n  \033[1;36m# The page says "Saved". Is the expense still there after a reload?\033[0m\n\n'
    show 'donewitness verify --plan examples/expenses.plan.json \
      --base-url http://127.0.0.1:8765 --run-dir .donewitness/fake-save \
      --app-command python examples/expenses_app.py --fault fake-save | grep "^Verdict:"' 1
    sleep 1
    printf '\n'
    show 'grep -E "AC-|assert_count" .donewitness/fake-save/receipt.txt' 0
    sleep 1
    printf '\n'
    show 'donewitness inspect --run-dir .donewitness/fake-save | grep "^Integrity:"' 0
    # asciinema 2 does not propagate the child exit status.
    touch session-complete
    exit
fi

cd "$(dirname "$0")/.."
root=$PWD
export DEMO_SCRIPT="$root/scripts/record_demo.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PYTHONPATH="$root/src" ASCIINEMA_CONFIG_HOME="$tmp/config"
python -m pip install --disable-pip-version-check --no-cache-dir --target "$tmp/tools" asciinema==2.4.0

# Use a fresh run directory without exposing absolute checkout paths in the cast.
mkdir "$tmp/examples"
cp examples/expenses{.plan.json,_app.py} "$tmp/examples/"
cd "$tmp"
TERM=xterm-256color PYTHONPATH="$tmp/tools:$PYTHONPATH" python -m asciinema rec \
    --cols 98 --rows 17 -e TERM -c 'bash "$DEMO_SCRIPT" --session' demo.cast </dev/null

if [[ ! -f session-complete ]] || ! grep -q 'Verdict: FAIL' demo.cast ||
    ! grep -q 'PASS *AC-VALIDATION' demo.cast || ! grep -q 'PASS *AC-TOTAL' demo.cast ||
    ! grep -q 'FAIL *AC-PERSISTENCE' demo.cast || ! grep -q 'assert_count failed at step 7' demo.cast ||
    ! grep -q 'Integrity: OK' demo.cast; then
    echo 'Unexpected recording. Check the dev venv, Chromium and port 8765.' >&2
    cat demo.cast >&2
    if [[ -f .donewitness/fake-save/receipt.txt ]]; then
        grep 'Reason:' .donewitness/fake-save/receipt.txt >&2
    fi
    exit 1
fi

get_agg() {
    [[ $(uname -sm) == "Linux x86_64" ]] || return 1
    curl -fsSL --max-time 60 -o agg \
        https://github.com/asciinema/agg/releases/download/v1.6.0/agg-x86_64-unknown-linux-gnu &&
    echo 'e160a1d18cd379c34f5797dfd791daba4cb2e0e91b0eb447ea1ebac5b53332ac  agg' | sha256sum -c - &&
    chmod +x agg && ./agg --version
}

if get_agg; then
    ./agg --theme dracula --font-family 'DejaVu Sans Mono' --font-size 18 \
        --line-height 1.2 --idle-time-limit 4 --last-frame-duration 5 demo.cast demo.gif
else
    echo 'agg unavailable. Rendering the recorded terminal output with Pillow.' >&2
    python -m pip install --disable-pip-version-check --no-cache-dir --target tools Pillow==11.3.0
    PYTHONPATH="$tmp/tools" python "$root/scripts/render_demo.py"
fi
[[ $(wc -c < demo.gif) -lt 5000000 ]]
mkdir -p "$root/docs/assets"
cp demo.cast demo.gif "$root/docs/assets/"
