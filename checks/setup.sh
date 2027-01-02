#!/bin/sh
# Says what the screen needs and whether it is there. It installs nothing.
cd "$(dirname "$0")/.." || exit 1
beside=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/..
missing=0
say() { [ -n "$2" ] && echo "there    $1" || { echo "missing  $1, $4: $3"; [ "$4" = needed ] && missing=1; }; }
first() { for f in "$@"; do [ -x "$f" ] && echo "$f" && return; done; }
say "git" "$(command -v git)" "Xcode's command line tools have it" needed
say "Python 3" "$(command -v python3)" "Xcode's command line tools have it" needed
say "e2d, the 2D engine" "$(first "$E2D" "$(command -v e2d)" "$beside/phantom-engine/tmp/target/release/e2d" "$beside/engine-2d/tmp/target/release/e2d")" "build https://github.com/axsaucedo/phantom-engine in a folder beside this one" needed
say "charts, for the reports" "$(first "$CHARTS" "$(command -v charts)" "$beside/phantom-charts/target/release/charts" "$beside/terminal-charts/target/release/charts")" "build https://github.com/axsaucedo/phantom-charts in a folder beside this one" "not needed for the screen"
say "ph, for the sessions" "$(command -v ph)" "https://github.com/axsaucedo/phantom-factory. Without it only commits are counted" "not needed"
exit $missing
