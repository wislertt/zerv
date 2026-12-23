# sourced by prepare and cleanup, which delete only from a run folder whose marker names it and this checkout
marker=.verify-zerv-run
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)

refuse() {
    echo "verify-zerv: refused, nothing deleted: $1" >&2
    exit 1
}

# sets run to the physical path of $1, which may be missing if its parent exists, and owner to its marker text
open_run_folder() {
    [ -n "$1" ] || refuse "no run folder given"
    case $1 in *'
'*) refuse "the run folder has a newline in its path" ;; esac
    case /$1/ in */../*) refuse "$1 has a .. in it" ;; esac
    case $1 in /*) folder=$1 ;; *) folder=./$1 ;; esac
    while [ "$folder" != "${folder%/}" ]; do folder=${folder%/}; done
    existing=${folder:-/}
    name=
    if [ ! -d "$existing" ]; then
        if [ -e "$existing" ] || [ -L "$existing" ]; then refuse "$1 is not a folder"; fi
        name=${folder##*/}
        existing=${folder%/*}
        existing=${existing:-/}
        [ -d "$existing" ] || refuse "neither $1 nor its parent folder exists"
    fi
    run=$(cd -P -- "$existing" && pwd -P) || refuse "cannot open $existing"
    # $() drops a newline that ends the current folder's name
    [ "$run" -ef "$existing" ] || refuse "cannot resolve $existing"
    if [ -n "$name" ]; then run=${run%/}/$name; fi
    owner=$(printf '%s\n%s' "$run" "$repo")
}

require_marker() {
    [ -f "$run/$marker" ] || refuse "$run has no $marker file"
    recorded=$(cat "$run/$marker") || refuse "cannot read $run/$marker"
    [ "$recorded" = "$owner" ] || refuse "$run/$marker names another folder or checkout: ${recorded:-nothing}"
}
