#!/bin/sh
# Puts the program phactory-metrics into a folder, which runs "now" of this repository from anywhere.
#   checks/install.sh FOLDER          never over a file that is not ours
#   checks/install.sh FOLDER remove   takes ours away again
into=${1:?the folder to put it into} file=$1/phactory-metrics mark="# phactory-metrics, by make install"
if [ -e "$file" ] || [ -L "$file" ]; then
  grep -qxF "$mark" "$file" 2>/dev/null || { echo "$file is there and not ours, so it stays as it is" >&2; exit 1; }
fi
[ "$2" = remove ] && { rm -f "$file"; echo "$file is gone"; exit; }
# The repository itself, also when this is a worktree of it, since those go away.
here=$(cd "$(dirname "$0")/.." && pwd)
main=$(dirname "$(git -C "$here" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$here/.git")")
quoted=$(printf %s "$main/now" | sed "s/'/'\\\\''/g")
mkdir -p "$into" && printf '#!/bin/sh\n%s\nexec '"'%s'"' "$@"\n' "$mark" "$quoted" > "$file.new" && chmod +x "$file.new" && mv "$file.new" "$file" || exit 1
echo "$file runs $main/now"
case ":$PATH:" in *":$into:"*) ;; *) echo "$into is not on your PATH, so only the Phactory Floor finds it there" ;; esac
