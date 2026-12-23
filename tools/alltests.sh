# every test file, five at a time, longest first; logs in shots/tests; FAIL lines and exit codes at the end
cd "$(dirname "$0")/.."; export O=shots/tests; mkdir -p $O; rm -f $O/*.log
one(){ s=$SECONDS; case $1 in *.py) PYTHONUTF8=1 uv run --no-sync python tests/$1;; *) node tests/$1;; esac > "$O/$1.log" 2>&1; echo "$1 exit $? in $((SECONDS - s)) s"; }; export -f one
{ ls tests | grep -E '^test_(roam|walk|people|panel)\.'; ls tests | grep -E '^test_.*\.(mjs|py)$' | grep -vE '^test_(roam|walk|people|panel)\.'; } | xargs -P "${JOBS:-5}" -I{} bash -c 'one {}'
grep -H FAIL $O/*.log; echo done
