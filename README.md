# Termux:Monet

Termux:Monet is an unofficial fork of [Termux](https://github.com/termux/termux-app) that themes the app with
[Material You](https://m3.material.io/) dynamic colors, plus a background image and blur options for the terminal,
the extra keys bar and the session drawer.

This fork was unmaintained for a while. The maintained repository is [noctyris/termux-monet](https://github.com/noctyris/termux-monet). It has been rebased onto current upstream Termux and no longer carries the
old, unsafe extras (remote bootstrap download, unneeded permissions, an exported native-activity loader that loaded
arbitrary libraries). The terminal engine, bootstrap installer and build toolchain now follow upstream.

## Requirements

- Android 8.0 (API 26) or newer.
- Android 12 (API 31) or newer for the Material You dynamic color palette. Older versions get the static fallback
  theme.
- The app uses the `com.termux` package name, so it cannot be installed next to the official Termux app. Back up
  your `$HOME` before switching.

## Features

- **Material You theming** — colors derived from the system wallpaper on Android 12+.
- **Background image** — set or remove it from the terminal context menu (*Style terminal*). Portrait and landscape
  variants are generated automatically.
- **Blurred extra keys / session drawer** — optional, in *Settings → Termux → Appearance*.
- **Monet background** — replaces the terminal background with the Material You surface color.
- **Termux:GUI settings** — the fork also exposes the Termux:GUI plugin preferences.

Everything else (terminal emulator, sessions, plugins, bootstrap, intents, RUN_COMMAND, etc.) is upstream Termux.

## Building

Requirements: JDK 17, Android SDK with platform 36 and build-tools 36.0.0, NDK 29.0.14206865.

```bash
echo "sdk.dir=$ANDROID_HOME" > local.properties
./gradlew :app:assembleDebug
```

Release builds are signed with the repository's debug key so that they can be installed for testing. Replace the
`signingConfigs` block with your own keystore before distributing builds.

The `versionCode` is derived from the semantic version (`major * 100000 + minor * 1000 + patch`, so `0.119.0` is
`119000`), which keeps it above the old fork's `1020`.

## Releases

Releases are built and published by GitHub Actions (`.github/workflows/release.yml`). Every push to `main` that
contains a change worth shipping creates a GitHub release:

- the version follows [Conventional Commits](https://www.conventionalcommits.org/) since the last tag: `fix:` and
  `perf:` bump the patch, `feat:` bumps the minor, `type!:` or `BREAKING CHANGE` bumps the major;
- `docs:`, `ci:`, `chore:`, `test:`, `style:` and `build:` commits do not trigger a release on their own, and commits
  scoped to CI or documentation (for example `fix(ci):`) are ignored as well;
- `[skip release]` in the head commit message suppresses the release;
- `workflow_dispatch` can force a patch/minor/major release, even without new commits, or build without publishing.

Each release ships per-ABI APKs, a universal APK and `sha256sums.txt`, after the unit tests pass.

Release signing uses the `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and
`ANDROID_KEY_PASSWORD` repository secrets. Without them the APKs are signed with the public test key and the
release notes say so; configure the secrets before distributing builds, because switching keys later requires
users to reinstall.

## Differences from upstream

| | Upstream Termux | Termux:Monet |
|---|---|---|
| App name | Termux | Termux:Monet |
| Min SDK | 21 | 26 |
| Theme | Material 2 | Material 3 / dynamic colors on Android 12+ |
| Background image & blur | no | yes |

The port tracks upstream `master` (the `0.119` development line). Upstream security and terminal fixes are
included.

## License

GPLv3, like Termux. See [LICENSE](LICENSE) and the additional license files in this repository.
