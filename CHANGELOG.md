# Changelog

## 0.2.0

- `init function` takes Go, a `.go` file or `--go-package`, and names the functions that it skips.
- `init function` takes C. It needs `gcc`.
- `init function` takes Java. It needs a JDK.
- Three new examples, one for each: Go's `path`, levenshtein.c and Google's Open Location Code.

## 0.1.3

- A plugin for Claude Code, with the skill for porting.
- A command is printed as a line that can be pasted into bash, with the same arguments and bytes of standard input. Binary
  input was printed as JSON, and `\n` as two characters.
- `check --all` lists every case that differs.
- Lines that differ only in bytes that are not UTF-8, or far to the right, no longer look the same.
- `try` on a command changes only the standard input of cases that have one, and says when there is none. Before, a program
  that reads files got its old cases again, counted as new. It still never changes arguments.
- After `try` added cases, `status` called every unit `todo`. It now shows the units with those cases as `differs`.
- The input and output of what runs are no longer written inside the project, where a program that lists its folder saw them.
- "and 3 more cases" counts cases, not differences.
- An argument such as `-7 % 3` is no longer part of the name of a unit. Record again to rename units.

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
