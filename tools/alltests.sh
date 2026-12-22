# every test file, in four groups side by side; logs in shots/tests; FAIL lines and exit codes at the end
cd "$(dirname "$0")/.."; O=shots/tests; mkdir -p $O; rm -f $O/*.log
run(){ for t in "$@"; do case $t in *.py) PYTHONUTF8=1 uv run --no-sync python tests/$t;; *) node tests/$t;; esac > "$O/$t.log" 2>&1; echo "$t exit $?"; done; }
L=($(ls tests | grep -E '^test_.*\.(mjs|py)$' | grep -v test_walk.py)); G=("" "" "" ""); for i in "${!L[@]}"; do G[$((i % 4))]+=" ${L[$i]}"; done
run test_walk.py ${G[0]} & run ${G[1]} & run ${G[2]} & run ${G[3]} & wait; grep -H FAIL $O/*.log; echo done
