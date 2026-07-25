#!/usr/bin/env bash
#
# Downloads a pinned Stockfish binary into backend/bin/.
#
# The version is pinned deliberately: engine evaluations must be reproducible.
# A different Stockfish version returns different centipawn scores, which would
# silently invalidate the curated test fixtures the feature layer is validated
# against (see docs/DEVELOPMENT_PLAN.md, Phase 2).
#
# The binary is gitignored (see .gitignore) — every developer and CI runner
# fetches it with this script.
#
# Usage:
#   scripts/download_stockfish.sh                    # auto-detect platform
#   scripts/download_stockfish.sh --force            # re-download
#   scripts/download_stockfish.sh --variant sse41-popcnt
#   scripts/download_stockfish.sh --version sf_17.1
#
set -euo pipefail

# ─── Pinned release ────────────────────────────────────────────────────────
STOCKFISH_VERSION="${STOCKFISH_VERSION:-sf_18}"
# Substring the binary must print in its UCI identity line. Guards against a
# corrupt download or a moved tag silently giving us the wrong engine.
EXPECTED_ID="${EXPECTED_ID:-Stockfish 18}"

RELEASE_BASE="https://github.com/official-stockfish/Stockfish/releases/download"

# Widest instruction set Stockfish ships a portable build for. Any x86-64 CPU
# runs it, so it is always the last fallback candidate.
PORTABLE_VARIANT="sse41-popcnt"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST_DIR="${REPO_ROOT}/backend/bin"

FORCE=0
VARIANT=""

# ─── Helpers ───────────────────────────────────────────────────────────────
log()  { printf '\033[0;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[0;33mwarning:\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[0;31merror:\033[0m %s\n' "$*" >&2; exit 1; }

usage() {
    sed -n '3,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 0
}

# Prints the widest SIMD variant this CPU is believed to support.
#
# Only Linux and macOS are probed, where the answer is cheap and reliable.
# Elsewhere we guess the common case (avx2, i.e. Intel Haswell / AMD Excavator
# and newer) and let the install loop fall back if the binary will not run —
# that check is authoritative on every platform, so a fragile Windows CPU probe
# would buy nothing.
preferred_variant() {
    case "$(uname -s)" in
        Linux)
            if grep -qm1 ' avx512vl\| avx512bw' /proc/cpuinfo 2>/dev/null; then
                echo "avx512"
            elif grep -qm1 ' avx2' /proc/cpuinfo 2>/dev/null; then
                echo "avx2"
            else
                echo "${PORTABLE_VARIANT}"
            fi
            ;;
        Darwin)
            if sysctl -n machdep.cpu.leaf7_features 2>/dev/null | grep -q AVX2; then
                echo "avx2"
            else
                echo "${PORTABLE_VARIANT}"
            fi
            ;;
        *)
            echo "avx2"
            ;;
    esac
}

# Sets PLATFORM_TEMPLATE (an asset name with @VARIANT@ as a placeholder) and
# BIN_EXT for the current platform.
resolve_platform() {
    local os arch
    os="$(uname -s)"
    arch="$(uname -m)"
    BIN_EXT=""

    case "${os}" in
        Linux)
            [ "${arch}" = "x86_64" ] || die "unsupported Linux architecture: ${arch}"
            PLATFORM_TEMPLATE="stockfish-ubuntu-x86-64-@VARIANT@.tar"
            ;;
        Darwin)
            if [ "${arch}" = "arm64" ]; then
                # Apple Silicon ships a single build with no SIMD variants.
                PLATFORM_TEMPLATE="stockfish-macos-m1-apple-silicon.tar"
            else
                PLATFORM_TEMPLATE="stockfish-macos-x86-64-@VARIANT@.tar"
            fi
            ;;
        MINGW* | MSYS* | CYGWIN*)
            PLATFORM_TEMPLATE="stockfish-windows-x86-64-@VARIANT@.zip"
            BIN_EXT=".exe"
            ;;
        *)
            die "unsupported operating system: ${os}"
            ;;
    esac
}

download() {
    local url="$1" out="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --progress-bar -o "${out}" "${url}"
    elif command -v wget >/dev/null 2>&1; then
        wget -q --show-progress -O "${out}" "${url}"
    else
        die "neither curl nor wget is available"
    fi
}

extract() {
    local archive="$1" dir="$2"
    case "${archive}" in
        *.tar)
            tar -xf "${archive}" -C "${dir}"
            ;;
        *.zip)
            if command -v unzip >/dev/null 2>&1; then
                unzip -q "${archive}" -d "${dir}"
            elif command -v python >/dev/null 2>&1; then
                # Git Bash ships no unzip; the project already requires Python.
                python -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" \
                    "${archive}" "${dir}"
            else
                die "cannot extract ${archive}: install unzip or python"
            fi
            ;;
        *)
            die "unknown archive format: ${archive}"
            ;;
    esac
}

# Prints the engine's UCI identity, or nothing if it cannot run. A binary built
# for an unsupported instruction set dies with SIGILL here, which is exactly
# the signal the install loop needs.
uci_identity() {
    printf 'uci\nquit\n' | "$1" 2>/dev/null | grep -m1 '^id name ' || true
}

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | cut -d' ' -f1
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | cut -d' ' -f1
    else
        echo "(sha256 tool unavailable)"
    fi
}

# Downloads, installs and verifies one variant. Returns non-zero if the
# resulting binary will not run on this machine.
try_install() {
    local variant="$1"
    local asset="${PLATFORM_TEMPLATE//@VARIANT@/${variant}}"
    local url="${RELEASE_BASE}/${STOCKFISH_VERSION}/${asset}"
    local work
    work="$(mktemp -d)"
    # shellcheck disable=SC2064  # expand work dir now, not at trap time
    trap "rm -rf '${work}'" RETURN

    log "Downloading ${asset} (${STOCKFISH_VERSION})"
    log "  ${url}"
    download "${url}" "${work}/${asset}"

    log "Extracting"
    extract "${work}/${asset}" "${work}"

    # Release archives nest the binary in a directory whose exact name has
    # changed between releases, so locate it rather than hard-coding a path.
    local binary
    binary="$(find "${work}" -type f -name "stockfish*${BIN_EXT}" \
        ! -name '*.tar' ! -name '*.zip' | head -n1)"
    [ -n "${binary}" ] || die "no Stockfish binary found inside ${asset}"

    mkdir -p "${DEST_DIR}"
    mv -f "${binary}" "${TARGET}"
    chmod +x "${TARGET}"

    log "Verifying"
    IDENTITY="$(uci_identity "${TARGET}")"
    if [ -z "${IDENTITY}" ]; then
        rm -f "${TARGET}"
        return 1
    fi

    case "${IDENTITY}" in
        *"${EXPECTED_ID}"*) ;;
        *) die "version mismatch: expected '${EXPECTED_ID}', got '${IDENTITY#id name }'" ;;
    esac
    return 0
}

# ─── Argument parsing ──────────────────────────────────────────────────────
while [ $# -gt 0 ]; do
    case "$1" in
        --force)   FORCE=1; shift ;;
        --variant) VARIANT="${2:?--variant requires a value}"; shift 2 ;;
        --version) STOCKFISH_VERSION="${2:?--version requires a value}"; shift 2 ;;
        -h|--help) usage ;;
        *)         die "unknown option: $1 (try --help)" ;;
    esac
done

# ─── Main ──────────────────────────────────────────────────────────────────
resolve_platform
TARGET="${DEST_DIR}/stockfish${BIN_EXT}"

if [ -x "${TARGET}" ] && [ "${FORCE}" -eq 0 ]; then
    existing="$(uci_identity "${TARGET}")"
    if [ -n "${existing}" ]; then
        log "Already installed: ${existing#id name }"
        log "  path: ${TARGET}"
        log "Run with --force to re-download."
        exit 0
    fi
    warn "existing binary at ${TARGET} does not run; replacing it"
fi

# Try the best-guess variant first, then the universally portable one. On a CPU
# without the assumed instruction set the first binary dies with SIGILL, which
# `try_install` reports so we can retry rather than leave a broken engine.
CANDIDATES="${VARIANT:-$(preferred_variant)}"
if [ -z "${VARIANT}" ] && [ "${CANDIDATES}" != "${PORTABLE_VARIANT}" ] \
   && [ "${PLATFORM_TEMPLATE}" != "${PLATFORM_TEMPLATE//@VARIANT@/}" ]; then
    CANDIDATES="${CANDIDATES} ${PORTABLE_VARIANT}"
fi

INSTALLED=0
# shellcheck disable=SC2086  # CANDIDATES is a deliberately word-split list
set -- ${CANDIDATES}
while [ $# -gt 0 ]; do
    candidate="$1"
    shift
    if try_install "${candidate}"; then
        INSTALLED=1
        break
    fi
    if [ $# -gt 0 ]; then
        warn "the ${candidate} build does not run on this CPU; trying ${1}"
    else
        warn "the ${candidate} build does not run on this CPU"
    fi
done

if [ "${INSTALLED}" -ne 1 ]; then
    die "no Stockfish ${STOCKFISH_VERSION} build runs on this machine." \
        "Retry without --variant to auto-detect, or pass --variant ${PORTABLE_VARIANT}."
fi

log "Installed ${IDENTITY#id name }"
log "  path:   ${TARGET}"
log "  sha256: $(sha256_of "${TARGET}")"
