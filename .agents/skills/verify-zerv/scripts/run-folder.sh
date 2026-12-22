# sourced by prepare and cleanup: only a new or empty run folder, or one this checkout prepared, may be deleted from
marker=.verify-zerv-run
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)

refuse() {
    echo "verify-zerv: refused, nothing deleted: $1" >&2
    exit 1
}

# sets run to the resolved path of $1 and owner to its marker text, or run to nothing when no such folder exists
accept_run_folder() {
    run=
    [ -n "$1" ] || refuse "no run folder given"
    if [ ! -e "$1" ] && [ ! -L "$1" ]; then return 0; fi
    [ -d "$1" ] || refuse "$1 is not a folder"
    run=$(CDPATH='' cd -- "$1" && pwd -P) || refuse "cannot open $1"
    owner=$(printf '%s\n%s' "$run" "$repo")
    if [ -f "$run/$marker" ]; then
        recorded=$(cat "$run/$marker") || refuse "cannot read $run/$marker"
        [ "$recorded" = "$owner" ] || refuse "$run/$marker names another folder or checkout: ${recorded:-nothing}"
        return 0
    fi
    contents=$(ls -A "$run") || refuse "cannot list $run"
    [ -z "$contents" ] || refuse "$run is not empty and has no $marker file"
}
