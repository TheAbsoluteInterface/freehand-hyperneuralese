#!/usr/bin/env bash
# No API calls. Assemble isolated fixtures from pinned, locally available sources.
set -euo pipefail
B=$(cd "$(dirname "$0")" && pwd)
mkdir -- "${1:?supply a NEW output directory}"
D=$(cd "$1" && pwd)
registry=${2:-${CARGO_HOME:-$HOME/.cargo}/registry/src}
fetch_local() {
    local key=$1 hash=$2 src
    for src in "$registry"/*/"$3"; do
        if [[ -f $src ]] && [[ $(sha256sum < "$src" | cut -d' ' -f1) == "$hash" ]]; then
            cp -- "$src" "$D/$key.good.rs"
            return
        fi
    done
    echo "Missing exact upstream file $3 under $registry" >&2; exit 1
}
fetch_local calendar 34d3a004d30a8f283793ec4c61b58f080d877b9f1178561cb3b784f92e0102d3 intl-0.4.1/src/calendar.rs
fetch_local easing 1d97a2bb343477f58cba9886985953e5175c1d5df49180ae337f8f59e40869b2 emath-0.38.1/src/easing.rs
fetch_local case 2ecb2c4489ad47cef1bedeb3a5e8403372d4d1ba2775a5033cd1402f4d049a94 inflections-1.1.1/src/case.rs
for key in ledger transit warehouse books calendar easing case; do
    mkdir "$D/$key"
    cp "$B/$key/hidden.rs" "$B/$key/task.txt" "$D/$key/"
    if [[ -f $B/$key/lib.rs ]]; then cp "$B/$key/lib.rs" "$D/$key/lib.rs"; else cp "$D/$key.good.rs" "$D/$key/original.rs"; fi
done
sed -e 's/day) >= (sy/day) > (sy/' -e 's/name, year - sy + 1/name, year - sy/' -e 's/day).rem_euclid(7) + 1/day).rem_euclid(7) + 0/' -e 's/weekday - 4/weekday - 3/' "$D/calendar.good.rs" > "$D/calendar/lib.rs"
sed -e 's/-(t \* (t - 2\.))/-(t * (t - 1.))/' -e '/^pub fn cubic_in(/,+2 s/t \* t \* t$/t * t/' -e '/^pub fn sin_in(/,+2 s/\.sin() + 1\./.cos() + 1./' "$D/easing.good.rs" > "$D/easing/lib.rs"
sed -e '/^pub fn to_kebab_case(/,/^}/ s/break_camel(\x27-\x27)/break_camel(\x27_\x27)/' -e '/^pub fn to_title_case(/,/^}/ s/char::to_lowercase/char::to_uppercase/' -e '/^pub fn to_constant_case(/,/^}/ s/swap_separator(c, \x27_\x27)/swap_separator(c, \x27-\x27)/' "$D/case.good.rs" > "$D/case/lib.rs"
rustc --edition 2021 -O "$B/rows.rs" -o "$D/rows"
"$D/rows" "$D"
