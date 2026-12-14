#!/usr/bin/env bash
set -euo pipefail

sources_dir=/etc/apt/sources.list.d
sources=$sources_dir/ubuntu.sources
legacy_sources=/etc/apt/sources.list

if [[ -e "$legacy_sources" ]]; then
  active_entry=$(awk '!/^[[:space:]]*(#|$)/ {print; exit}' "$legacy_sources")
  if [[ -n "$active_entry" ]]; then
    printf '%s contains an active apt source; expected only comments or blank lines on Noble.\n' "$legacy_sources" >&2
    exit 1
  fi
fi

has_release_indexes() {
  local base=$1 pocket
  for pocket in noble noble-updates noble-backports noble-security; do
    curl --head --fail --silent --show-error --connect-timeout 5 --max-time 10 \
      "$base/dists/$pocket/InRelease" >/dev/null || return 1
  done
}

mirror=
for candidate in https://archive.ubuntu.com/ubuntu https://mirrors.mit.edu/ubuntu; do
  echo "Checking Ubuntu release indexes at $candidate"
  if has_release_indexes "$candidate"; then
    mirror=$candidate
    break
  fi
done
if [[ -z $mirror ]]; then
  echo 'No configured Ubuntu mirror has reachable indexes for all four Noble pockets.' >&2
  exit 1
fi

# Keep the runner's suites, components, and signing key while bypassing its Azure mirror list.
sudo sed -E -i 's#^URIs:[[:blank:]]+(mirror\+file:/etc/apt/apt-mirrors\.txt|https?://(azure\.archive|archive|security)\.ubuntu\.com/ubuntu/?|https://mirrors\.mit\.edu/ubuntu)$#URIs: '"$mirror"'#' "$sources"
if ! configured_uris=$(grep -i '^URIs:' "$sources") ||
   grep -Fvxq "URIs: $mirror" <<< "$configured_uris"; then
  printf 'Expected every URIs line in %s to select %s.\n' "$sources" "$mirror" >&2
  exit 1
fi

shopt -s nullglob
for source in "$sources_dir"/*.list "$sources_dir"/*.sources; do
  [[ "$source" == "$sources" ]] && continue
  sudo mv -T -- "$source" "$source.disabled"
  printf 'Disabled apt source %s -> %s\n' "$source" "$source.disabled"
done

printf 'Acquire::Retries "3";\n' | sudo tee /etc/apt/apt.conf.d/80-vibemol-retries >/dev/null

active_sources=("$sources_dir"/*.sources "$sources_dir"/*.list)
echo 'Active apt sources:'
for source in "${active_sources[@]}"; do
  case "$source" in
    *.sources) awk 'tolower($0) ~ /^uris:/ {print}' "$source" ;;
    *.list) awk '/^[[:blank:]]*deb(-src)?[[:blank:]]/ {print}' "$source" ;;
  esac
done
if (( ${#active_sources[@]} != 1 )) || [[ "${active_sources[0]}" != "$sources" ]]; then
  printf 'Expected %s to be the only active apt source file.\n' "$sources" >&2
  exit 1
fi
