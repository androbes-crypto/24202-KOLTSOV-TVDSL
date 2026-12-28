#!/bin/bash

cd "$(dirname "$0")"
mkdir -p logs build

PROPS="answer_after_request no_stale retry_bound fail_only_after_retries finish always_answered"

VARIANTS=(
    "main|"
    "bug_noseq|-DBUG_NOSEQ"
    "bug_nolimit|-DBUG_NOLIMIT"
    "seq2|-DSEQ=2"
    "wrap|-DNREQ=5 -DSEQ=4"
    "big|-DNREQ=6 -DSEQ=6"
)

check_variant() {
    name=$1
    flags=$2
    echo "=== $name ${flags:-(параметры по умолчанию)}"
    cp -p reqresp.pml build/
    cd build
    rm -f pan pan.* *.trail
    spin -a $flags reqresp.pml > /dev/null || exit 1
    cc -O2 -DREACH -o pan pan.c 2> /dev/null || exit 1
    for p in $PROPS; do
        log=../logs/${name}_${p}.txt
        ./pan -a -i -N $p > $log 2>&1
        errors=$(grep -o "errors: [0-9]*" $log | tail -1)
        states=$(grep "states, stored" $log | tail -1 | awk '{print $1}')
        if [ "$errors" = "errors: 0" ]; then
            result="выполняется"
        else
            result="НАРУШЕНО"
            spin -t -p -g -l $flags reqresp.pml > ../logs/${name}_${p}.trail.txt 2>&1
            rm -f *.trail
        fi
        printf "  %-26s %-12s состояний: %s\n" $p "$result" "$states"
    done
    cd ..
}

for v in "${VARIANTS[@]}"; do
    name=${v%%|*}
    flags=${v#*|}
    if [ -n "$1" ] && [ "$1" != "$name" ]; then
        continue
    fi
    check_variant "$name" "$flags"
done
