# Changelog

## Unreleased

- A plugin for Claude Code, with the skill for porting.

## 0.1.2

- The type `like`: `try` puts new arguments together from those on the tape. Use it for text with a format, such as a version.
- A port of all 38 functions of npm's semver 7.8.6, as an example.

## 0.1.1

- On a machine without `zstd`, the script that fetches the compiler failed with an error of `tar`. It now says what to install.
- `init example` writes a small port with a mistake, to see the tool find it.
- The compiler goes to `~/.cache/rattle-toolchain` by itself, so `TOOLCHAIN` is only for another place.
- The repository opens in GitHub Codespaces, for those without Linux.
- The README is run word for word on an empty Ubuntu after each change.

## 0.1.0

The first release.

- Checks a Rattle port of a function, a command or a server against its original.
- Drivers for functions in Python, JavaScript, TypeScript, PHP and Ruby.
- `try` runs cases that nobody recorded, and keeps those that differ.
- `init` writes a Rattle project with a workflow that proves, builds and checks it on GitHub.
