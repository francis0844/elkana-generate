#!/bin/bash
# macOS: double-click this file in Finder to install Elkana Generate.
cd "$(dirname "$0")" || exit 1
bash ./install.sh "$@"
code=$?
echo
[ $code = 0 ] && echo "All set. Restart your AI app (Claude, Codex, Cursor, ...) so it loads the skill." \
               || echo "See STILL TO DO above, then double-click this file again."
read -r -p "Press Return to close this window."
exit $code
