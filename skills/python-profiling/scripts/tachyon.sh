#!/usr/bin/env bash
# Usage: tachyon.sh [--standalone | --no-default-groups --group NAME --extra NAME] run ...
# Run from the project, not the skill directory. Arguments after run belong to Tachyon.
set -eo pipefail

die() { echo "tachyon: $*" >&2; exit 1; }

standalone=false
groups=()
while [[ ${1:-} != run ]]; do
	case ${1:-} in
		--standalone) standalone=true; shift ;;
		--no-default-groups) groups+=("$1"); shift ;;
		--group|--extra)
			[[ -n $2 && $2 != -* ]] || die "$1 needs a name"
			groups+=("$1" "$2"); shift 2 ;;
		*) die 'expected [--standalone | --no-default-groups --group NAME --extra NAME] run [profiler options] script.py [args]' ;;
	esac
done

# Look up the project from the caller's directory, even for a probe kept elsewhere.
dir=$PWD
while [[ $dir != / && ! -f $dir/pyproject.toml ]]; do
	dir=$(dirname "$dir")
done
[[ -f $dir/pyproject.toml ]] || standalone=true
if $standalone && (( ${#groups[@]} )); then
	die 'dependency groups and extras require a project'
fi

# Only sign a private, independent copy of the uv installation. The minor-version
# directory can be a symlink whose target changes on upgrade.
mac_python() (
	# Bash clears errexit inside command substitutions.
	set -e
	umask 077
	prefix=$(cd -P "$(dirname "$1")/.." && pwd -P)
	original=$prefix/bin/python3.15
	[[ -f $original && ! -L $original && $original -ef $1 ]] || die "unexpected Python layout: $1"
	cache=${XDG_CACHE_HOME:-$HOME/.cache}/tachyon
	[[ $cache == /* && ! -L $cache ]] || die "expected a private cache directory: $cache"
	mkdir -p "$cache"
	[[ -O $cache ]] || die "not the owner of $cache"
	chmod 700 "$cache"
	digest=$(/usr/bin/shasum -a 256 "$original")
	key=${prefix##*/}-${digest%% *}
	python=$cache/$key/bin/python3.15
	if [[ ! -d $cache/$key ]]; then
		stage=$(/usr/bin/mktemp -d "$cache/.build.XXXXXXXX")
		trap 'rm -rf "$stage"' EXIT
		/bin/cp -R -P "$prefix" "$stage/$key"
		copy=$stage/$key/bin/python3.15
		[[ -f $copy && ! -L $copy && ! -L $stage/$key/bin && ! $copy -ef $original ]] || die 'unsafe interpreter copy'
		echo '{"com.apple.security.get-task-allow":true}' |
			/usr/bin/plutil -convert xml1 -o "$stage/allow.plist" -
		/usr/bin/codesign --force --sign - --entitlements "$stage/allow.plist" "$copy"
		/usr/bin/codesign --verify --strict "$copy"
		# Publish only a complete installation. Another launch may have won the race.
		/bin/mv -n "$stage/$key" "$cache/" || [[ -d $cache/$key ]]
	fi
	[[ -x $python && ! -L $python && ! $python -ef $original ]] || die "invalid cached interpreter: $python"
	printf '%s\n' "$python"
)

command -v uv >/dev/null || die 'uv is required to locate CPython 3.15'
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV UV_NO_SYNC UV_NO_PROJECT UV_FROZEN
export PYTHONNOUSERSITE=1
python=$(uv python find --system --managed-python 3.15) || die 'requires an installed uv-managed CPython 3.15'
if [[ $(uname -s) == Darwin ]]; then
	python=$(mac_python "$python")
fi
if $standalone; then
	exec "$python" -m profiling.sampling "$@"
fi
exec uv run --isolated --locked --no-python-downloads --python "$python" "${groups[@]}" \
	python -m profiling.sampling "$@"
