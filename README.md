# The Gaming Crib Hosting

Apps for the Gaming Crib hosting panels.

**Downloads:** see the [latest release](../../releases/tag/latest). It is rebuilt automatically whenever the code changes, and its title says when it was last updated.

| Platform | What it does |
|---|---|
| Android | Game servers and web hosting panels in one app, with optional app lock, auto login, a banner when a panel is down, and downloads that save to your Downloads folder |
| Windows, macOS, Linux | A menu for Game servers, Web hosting and Billing that opens your choice in its own window |

## Layout

- `android/` is the Android app source (Java).
- `desktop/` is the desktop launcher (Go).
- `tools/` builds everything. `python tools/build.py` makes the desktop files. `tools/apk.py` and `tools/aab.py` make the Android APK and Play bundle without needing the Android SDK.
- `store/privacy.html` is the privacy policy page.
- `.github/workflows/release.yml` builds everything and refreshes the release.

## Setting up the automatic release

1. In the repository, open **Settings → Secrets and variables → Actions** and add two secrets: `KEYSTORE_BASE64` (the signing key file, base64 encoded) and `KEYSTORE_PASSWORD`.
2. Without those secrets the release still builds the Windows, macOS and Linux files, but skips the Android files.
3. Never commit the signing key or its password. `.gitignore` blocks `*.jks` and `signing/`.

To run a build by hand, open the **Actions** tab, choose **Build and update release** and tap **Run workflow**.
