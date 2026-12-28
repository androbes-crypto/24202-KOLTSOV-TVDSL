#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset FUNNY_HW1 FUNNY_HW2 FUNNY_HW3
case "${1:-all}" in
    all|hw)
        for dir in vendor/hw1 vendor/hw2 vendor/hw3 vendor/hw4; do
            echo "$dir"
            (cd "$dir" && python3 -m unittest discover -s tests)
        done
        if [ "${1:-all}" = hw ]; then exit 0; fi
        python3 tests/test_project.py -v
        ;;
    T0|T1|Final) python3 tests/test_project.py "$1" -v ;;
    *) echo "usage: ./test.sh [hw|T0|T1|Final]" >&2; exit 2 ;;
esac
