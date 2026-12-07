#!/bin/bash
# Builds the native Layerling app (macOS): one window with the local editor, no browser.
#   build-layerling-app.sh <app path> <editor url> <launchd server label>
# Needs swiftc (Xcode command line tools). Exit 1 if it can't build.
set -e
APP="$1"; URL="${2%/}/"; LABEL="$3"
HERE="$(cd "$(dirname "$0")/.." && pwd)/templates/layerling-app"
command -v swiftc >/dev/null || exit 1
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
swiftc -O -o "$TMP/Layerling" "$HERE/Launcher.swift" -framework AppKit -framework WebKit 2>"$TMP/err" || { cat "$TMP/err" >&2; exit 1; }
rm -rf "$APP"; mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
mv "$TMP/Layerling" "$APP/Contents/MacOS/Layerling"
cp "$HERE/Layerling.icns" "$APP/Contents/Resources/Layerling.icns"
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>CFBundleDisplayName</key><string>Layerling</string>
	<key>CFBundleExecutable</key><string>Layerling</string>
	<key>CFBundleIconFile</key><string>Layerling</string>
	<key>CFBundleIdentifier</key><string>com.layerling.local-launcher</string>
	<key>CFBundleName</key><string>Layerling</string>
	<key>CFBundlePackageType</key><string>APPL</string>
	<key>CFBundleShortVersionString</key><string>1.2</string>
	<key>CFBundleVersion</key><string>4</string>
	<key>ElkanaLaunchMarker</key><true/>
	<key>LSMinimumSystemVersion</key><string>13.0</string>
	<key>NSHighResolutionCapable</key><true/>
	<key>NSPrincipalClass</key><string>NSApplication</string>
	<key>LayerlingURL</key><string>$URL</string>
	<key>LayerlingServerLabel</key><string>$LABEL</string>
	<key>CFBundleURLTypes</key>
	<array><dict>
		<key>CFBundleURLName</key><string>Layerling editor</string>
		<key>CFBundleURLSchemes</key><array><string>layerling-app</string></array>
	</dict></array>
</dict>
</plist>
PLIST
codesign --force --sign - "$APP" >/dev/null 2>&1 || true
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP" 2>/dev/null || true
