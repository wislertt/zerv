#!/bin/bash
set -e

REPO="wislertt/zerv"
BINARY_NAME="zerv"

get_latest_release() {
    local response="$(curl --silent "https://api.github.com/repos/$REPO/releases/latest")"
    if printf '%s\n' "$response" | grep -q '"message":.*rate limit'; then
        echo "Error: GitHub's API rate limit is reached, so the latest version is unknown." >&2
    fi
    printf '%s\n' "$response" |
        grep '"tag_name":' |
        sed -E 's/.*"([^"]+)".*/\1/'
}

detect_target() {
    local platform=$(uname -s)
    local arch=$(uname -m)

    case "$platform" in
        Linux*)
            local libc="gnu"
            if ldd --version 2>&1 | grep -q "musl"; then
                libc="musl"
            fi
            case "$arch" in
                x86_64|amd64) echo "x86_64-unknown-linux-$libc" ;;
                aarch64|arm64) echo "aarch64-unknown-linux-$libc" ;;
                *) echo "Unsupported architecture: $arch" >&2; exit 1 ;;
            esac ;;
        Darwin*)
            case "$arch" in
                x86_64|amd64) echo "x86_64-apple-darwin" ;;
                aarch64|arm64) echo "aarch64-apple-darwin" ;;
                *) echo "Unsupported architecture: $arch" >&2; exit 1 ;;
            esac ;;
        CYGWIN*|MINGW*|MSYS*)
            case "$arch" in
                x86_64|amd64) echo "x86_64-pc-windows-msvc" ;;
                aarch64|arm64) echo "aarch64-pc-windows-msvc" ;;
                *) echo "Unsupported architecture: $arch" >&2; exit 1 ;;
            esac ;;
        *)
            echo "Unsupported platform: $platform" >&2; exit 1 ;;
    esac
}

# readlink -f is missing before macOS 12.3
resolve_link() {
    local path="$1" link hops=0
    while [ -L "$path" ]; do
        hops=$((hops + 1))
        if [ "$hops" -gt 40 ]; then
            echo "Error: $1 is a symlink loop." >&2
            exit 1
        fi
        link=$(readlink "$path")
        case "$link" in
            /*) path="$link" ;;
            *) path="$(dirname "$path")/$link" ;;
        esac
    done
    echo "$path"
}

tmp_path=""
trap 'rm -f "$tmp_path"' EXIT
trap 'exit 1' HUP INT TERM

main() {
    local target
    target=$(detect_target)
    local version=${1:-${ZERV_VERSION:-$(get_latest_release)}}
    local asset_name="${BINARY_NAME}-${target}"

    if [ -z "$version" ]; then
        echo "Error: Could not find the latest version of $BINARY_NAME. Pass one by hand:" >&2
        echo "  curl -sSL https://raw.githubusercontent.com/$REPO/main/scripts/install.sh | bash -s vX.X.X" >&2
        echo "Versions: https://github.com/$REPO/releases" >&2
        exit 1
    fi

    case "$target" in
        *-windows-*) asset_name="${asset_name}.exe" ;;
    esac

    local download_url="https://github.com/$REPO/releases/download/$version/$asset_name"
    local install_dir="$HOME/.local/bin"
    local binary_path="$install_dir/$BINARY_NAME"

    echo "Installing $BINARY_NAME $version for $target..."
    echo "Download URL: $download_url"

    mkdir -p "$install_dir"

    if [ -d "$binary_path" ]; then
        echo "Error: $binary_path is a directory. Move or remove it, then install again." >&2
        exit 1
    fi

    local file_path
    file_path=$(resolve_link "$binary_path")

    # beside the file it replaces, so the mv below is atomic
    tmp_path=$(mktemp "$(dirname "$file_path")/.$BINARY_NAME.XXXXXX")

    if ! curl -fL "$download_url" -o "$tmp_path"; then
        echo "Error: Failed to download $asset_name $version. Versions: https://github.com/$REPO/releases" >&2
        case "$version" in
            v*) ;;
            *) echo "Versions start with a v: try v$version" >&2 ;;
        esac
        exit 1
    fi

    # Check if downloaded file is actually a binary (not an error page)
    if [ ! -s "$tmp_path" ] || file "$tmp_path" | grep -q "text"; then
        echo "Error: Downloaded file is not a valid binary: $download_url" >&2
        exit 1
    fi

    chmod 755 "$tmp_path"
    mv -f "$tmp_path" "$file_path"

    echo "$BINARY_NAME installed to $binary_path"
    echo "Make sure $install_dir is in your PATH"

    if ! echo "$PATH" | grep -q "$install_dir"; then
        echo "Add this to your shell profile:"
        echo "export PATH=\"\$HOME/.local/bin:\$PATH\""
    fi
}

main "$@"
