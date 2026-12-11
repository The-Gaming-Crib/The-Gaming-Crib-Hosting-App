# Android app source

The Java source and resources for the Android app. The release workflow builds it with `tools/apk.py` and `tools/aab.py` (see the main README), which do not need the Android SDK.

`build.gradle` files are included for opening the project in Android Studio. They have not been compiled with the real Android SDK. Supply a signing key through the `KEYSTORE_FILE`, `KEYSTORE_PASSWORD` and `KEY_ALIAS` environment variables, and never commit it.
