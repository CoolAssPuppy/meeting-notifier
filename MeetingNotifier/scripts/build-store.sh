#!/bin/bash
#
# Builds the Mac App Store edition from Store/project.yml.
#
#   ./scripts/build-store.sh            Unsigned Release build, for a local check
#   ./scripts/build-store.sh archive    Signed archive, exported for App Store Connect
#
# Archive mode exports a .pkg to dist/store-export and does not upload it. To
# upload, rerun with UPLOAD=1 once the owner has asked for a build. Apple allows
# about 20 uploads per app per day.
#
# Needs doppler (meeting-notifier/prd provides POSTHOG_PUBLIC_KEY) and xcodegen.
# Archive mode also needs ASC_KEY_PATH, ASC_KEY_ID and ASC_ISSUER_ID. The export
# signs with the Apple Distribution and 3rd Party Mac Developer Installer
# certificates in the login keychain and the "Meeting Notifier Mac App Store"
# profile, so it works with a key that has no cloud signing access.

set -euo pipefail

MODE="${1:-build}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT="$REPO_ROOT/Store/MeetingNotifierStore.xcodeproj"
DIST="$REPO_ROOT/dist"

POSTHOG_PUBLIC_KEY="$(doppler secrets get POSTHOG_PUBLIC_KEY \
  --project "${DOPPLER_PROJECT:-meeting-notifier}" --config "${DOPPLER_CONFIG:-prd}" --plain 2>/dev/null || true)"
if [ -z "$POSTHOG_PUBLIC_KEY" ]; then
  echo "Error: missing POSTHOG_PUBLIC_KEY in Doppler meeting-notifier/prd" >&2
  exit 1
fi

echo "==> Generating Store/MeetingNotifierStore.xcodeproj"
xcodegen generate --spec "$REPO_ROOT/Store/project.yml" --project "$REPO_ROOT/Store" --quiet

case "$MODE" in
  build)
    xcodebuild -project "$PROJECT" -scheme MeetingNotifierStore -configuration Release \
      -derivedDataPath "$REPO_ROOT/build/store" CODE_SIGNING_ALLOWED=NO \
      POSTHOG_API_KEY="$POSTHOG_PUBLIC_KEY" build
    echo "==> Built $REPO_ROOT/build/store/Build/Products/Release/Meeting Notifier.app"
    ;;
  archive)
    : "${ASC_KEY_PATH:?set ASC_KEY_PATH}" "${ASC_KEY_ID:?set ASC_KEY_ID}" "${ASC_ISSUER_ID:?set ASC_ISSUER_ID}"
    AUTH=(-allowProvisioningUpdates -authenticationKeyPath "$ASC_KEY_PATH"
          -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID")
    ARCHIVE="$DIST/MeetingNotifierStore.xcarchive"
    EXPORT_DIR="$DIST/store-export"
    OPTIONS_DIR="$(mktemp -d)"
    OPTIONS="$OPTIONS_DIR/ExportOptions.plist"
    trap 'rm -rf "$OPTIONS_DIR"' EXIT
    DESTINATION="export"
    [ "${UPLOAD:-0}" = "1" ] && DESTINATION="upload"
    cat > "$OPTIONS" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>method</key><string>app-store-connect</string>
    <key>destination</key><string>$DESTINATION</string>
    <key>signingStyle</key><string>manual</string>
    <key>signingCertificate</key><string>Apple Distribution</string>
    <key>installerSigningCertificate</key><string>3rd Party Mac Developer Installer</string>
    <key>provisioningProfiles</key>
    <dict>
        <key>com.strategicnerds.meetingnotifier</key><string>Meeting Notifier Mac App Store</string>
    </dict>
    <key>teamID</key><string>955GSY56UT</string>
</dict>
</plist>
PLIST
    rm -rf "$ARCHIVE" "$EXPORT_DIR"
    xcodebuild -project "$PROJECT" -scheme MeetingNotifierStore -configuration Release \
      -archivePath "$ARCHIVE" POSTHOG_API_KEY="$POSTHOG_PUBLIC_KEY" "${AUTH[@]}" archive
    "$REPO_ROOT/scripts/check-no-secrets.sh" "$ARCHIVE/Products/Applications/Meeting Notifier.app"
    xcodebuild -exportArchive -archivePath "$ARCHIVE" -exportPath "$EXPORT_DIR" \
      -exportOptionsPlist "$OPTIONS" "${AUTH[@]}"
    echo "==> Exported to $EXPORT_DIR (destination: $DESTINATION)"
    ;;
  *)
    echo "Usage: $0 [build|archive]" >&2
    exit 2
    ;;
esac
