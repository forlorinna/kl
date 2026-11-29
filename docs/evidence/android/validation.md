# Android candidate validation

The local Linux build used Godot 4.7.2 and the official 4.7.2 Android template verified by SHA-512. Android Build Tools 36.0.0, platform-tools 37.0.3 and OpenJDK 21.0.13 were present. The candidate uses the stock template platform levels, minSdk 24 and targetSdk 36. The signing key is local and excluded. The exporter discards a compiled themed-icon entry still declared in its resource table. The candidate build restores the compiled resource before zipalign and signing. Final badging, signature and alignment were rechecked after that step.

The API 36 software emulator advertises x86_64 and arm64-v8a native translation, with 4096-byte guest pages. There is no KVM. The emulator accepted an ADB transfer but PackageManager refused installation because boot was incomplete. The Android SystemServer Watchdog then terminated the booting system server. See the raw ADB and watchdog logs. Therefore neither Android install nor launch, native touch, GPU rendering, file-picker behavior, 16 KB device boot and Android 17 compatibility have pass evidence.

The final candidate was copied to the shared workspace handoff location and validated by reading that artifact back. The GitHub integration rejected remote repository creation with HTTP 403; no public release URL or GitHub Actions run was produced.
