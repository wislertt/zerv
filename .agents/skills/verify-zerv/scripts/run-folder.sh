# sourced by prepare and cleanup, which delete only from a run folder whose marker names it and this checkout
marker=.verify-zerv-run
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)

refuse() {
    echo "verify-zerv: refused, nothing deleted: $1" >&2
    exit 1
}

# sets run to the resolved path of $1, and owner to the marker text of a run folder there
open_run_folder() {
    [ -n "$1" ] || refuse "no run folder given"
    [ -d "$1" ] || refuse "$1 is not a folder"
    run=$(CDPATH='' cd -- "$1" && pwd -P) || refuse "cannot open $1"
    owner=$(printf '%s\n%s' "$run" "$repo")
}

require_marker() {
    [ -f "$run/$marker" ] || refuse "$run has no $marker file"
    recorded=$(cat "$run/$marker") || refuse "cannot read $run/$marker"
    [ "$recorded" = "$owner" ] || refuse "$run/$marker names another folder or checkout: ${recorded:-nothing}"
}
