# Contract between the parts

This file fixes what the tool, the Rattle side, the examples and the brand agree on. Change it first, then the code.

## What the tool is

Rattle Anything checks a [Rattle](https://github.com/anthropics/rattle) port against the program it replaces. The original can
be **a function, a command or a server**, in any language. The tool records what the original does, runs the same cases
through the port, tries inputs that nobody recorded, and says which parts match and which also have a proved contract.
A person or a coding agent writes the port: the tool translates nothing. It is written in Rattle. Unofficial, not affiliated
with Anthropic.

Three claims are never mixed up: the port **answers the same** on the cases that ran, a **contract is proved** for every
input, and everything else is **not shown**.

## A project

One folder holds one port. Its parts are called **units**:

| Kind | A unit is | A case is | An answer is |
|---|---|---|---|
| `function` | a function, as `isleap` | its arguments | the value, or the error, and what it printed |
| `command` | the program with the flags it got, as `wc -l` | arguments, standard input, environment | exit code, standard output, standard error |
| `server` | a method and a path, as `GET /price/:n` | an HTTP request | status, chosen headers, body |

```
.rattle-anything/config.json    what to run
.rattle-anything/tape.jsonl     the recorded cases and answers
.rattle-anything/evidence.json  the last check
.rattle-anything/proofs.json    the contracts that Rattle accepted
.rattle-anything/driver.*       for a function: calls the original
.rattle-anything/run/           a server's output, a long standard input to paste, and what a compiled driver builds. Not committed
rattle/port/src/main.rt         the port
rattle/rules/                   the part with contracts: src/lib.rt, specs/, proofs/, BUILD.bazel
rattle/bridge/                  for a function: reads the calls, writes the answers
rattle/vendor/rattle_http/      for a server
rattle/{toolchain,build,prove}  scripts
.github/workflows/rattle.yml    does all of it on GitHub
```

## Commands

One binary, `rattle-anything`, for x86-64 Linux. Programs are started by libc's `posix_spawnp`, never through a shell.
Exit codes: 0 pass, 1 a check failed, 2 usage error, 3 a program or a server can't be reached.

| Command | Does |
|---|---|
| `init function FILE [NAME[:TYPE,TYPE]..]` | Writes the config, a driver for the language of FILE (`.py`, `.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.php`, `.rb`, `.go`, `.c`, `.java`) and the Rattle project, with a stub for each function. Without names it takes all that the driver finds. `--python-module calendar` takes an installed module instead of FILE, and `--go-package path` a Go package. |
| `init command -- PROGRAM ARGS..` | The same for a command. |
| `init server --url URL [-- PROGRAM ARGS..]` | The same for a server. Without a program, it has to be running already. |
| `init example` | Writes a Python function and a port of it with a mistake, for the README. |
| `record [--cases FILE] [--count 100] [--port 4100]` | Runs the original and writes the tape. The usual FILE is `cases.jsonl`. Functions get generated arguments as well. A server without `--cases` is recorded through a proxy on `--port`. |
| `stubs` | Puts a stub for each unit of the tape that the port doesn't name into `rattle/port/src/main.rt`, above the line `// UNITS`. |
| `settle [--write]` | Runs the tape on the original again. What differs is printed as `ignore` rules, and `--write` adds them. |
| `check [--only UNIT] [--all]` | Runs the tape on the port, prints each difference with the first case that has it, or with `--all` every case, writes `evidence.json`. |
| `try [--count 200] [--seed N]` | Functions and commands: runs new cases on the original and on the port. For a command only the standard input of recorded cases that have one is changed, never an argument or the environment: a changed argument could make the original write or delete a file. With nothing to change it says so and exits with 1. A case that differs is added to the tape, so the next `check` has it, and `status` shows its unit as `differs`. |
| `status [--svg FILE]` | One line for each unit, and the figure. |
| `front [--port 4200]` | Servers: units that are `matches` or `proved` go to the port, the rest to the original. |
| `proofs FOLDER` | Lists the contracts of a crate. `rattle/prove` runs it after Rattle accepted that crate. |

`-C DIR` picks the project folder. `init` never overwrites a file.

A unit of a command is its name and the arguments that begin with `-`, up to `--` and without what follows `=`. One with a
space in that part, as `-7 % 3`, is not a flag.

For a command, `check` and `try` print a case as a line for bash, to be run in the project folder:
`printf %b '1e2\n' | jq -c .`, or `jq -n 1 < /dev/null` for no input. It has the environment of the config and of the case,
the original's words and the arguments. A standard input of more than 2000 bytes is written to `.rattle-anything/run/` instead.

The input and output of what runs are in a temporary folder outside the project. A program that reads its folder still sees
`.rattle-anything/` and `rattle/`. `record` makes `tape.jsonl` and `evidence.json` before it runs a command, so that the names
there stay the same, but their contents and sizes change: keep such a program's files in a subfolder and name that.

## config.json

```json
{
  "name": "calendar",
  "kind": "function",
  "original": {"run": ["python3", ".rattle-anything/driver.py", "calendar"]},
  "port": {"run": ["rattle/out/port"]},
  "functions": {"isleap": ["int"], "monthrange": ["int", "int"]},
  "seconds": 10,
  "ignore": [{"unit": "GET /now", "path": "$.now", "why": "clock"}]
}
```

- A driver that is compiled has `"build"` beside `"run"` in `original`: it runs before the calls, and may take 10 minutes.
- Programs run in the project folder. `seconds` is the limit for one case, or for one batch of calls.
- `functions`: the types that arguments are generated from. `bool`, `int`, `nat`, `float`, `str`, `any`, `list T`, `T?`.
  With `like`, `try` puts together pieces of what this argument is on the tape, and `record` takes only the cases of your file.
- A server has `"url"` beside `"run"` in `original` and `port`, and `"headers"` (compared, `content-type` by default) and
  `"units"` (patterns such as `GET /tag/:name`).
- `"env"` has environment variables for both sides, such as `{"LC_ALL": "C"}`.
- A command has `"stderr": false` if its messages needn't match.
- An `ignore` rule needs a `why`. `check` prints how many values each one hid, and fails on a rule that hid none.
- A command that prints the time it took: `settle --write` ignores the whole of `stdout` (or `stderr`) of that unit, not only
  the number. The exit code is still compared. To compare the rest, or lines in any order, run both sides through a script of
  your own that removes the time or sorts the lines, and keeps the exit code.

## The driver protocol

Any program that follows this can stand for the original or the port of a function, so a language without a ready driver needs
a few lines of its own.

- It reads one case a line from standard input: `{"fn":"isleap","args":[2000]}`.
- It writes one answer a line to standard output, in the same order, and nothing else there:
  `{"ok":true}`, or `{"error":"ValueError: bad year"}`. What the function printed goes in `"printed"`, if anything.
  `{"todo":true}` means not ported yet.
- With the one extra argument `--describe` it writes `{"functions":{"isleap":["int"]}}` instead. Drivers only. It may add
  `"skipped":{"name":"why"}` for the functions that it can't call, and `init` prints them.
- A float is written with a `.` or an exponent. `NaN` and the infinities are `{"$float":"nan"}`, `"inf"`, `"-inf"`. Bytes are
  `{"$bytes":"base64"}`.
- If it dies in the middle, the case it was on counts as `{"crash":134}`, and it is started again with the rest.

The driver for Go answers `error: MESSAGE` for a returned error and `panic: MESSAGE` for a panic. A number that doesn't fit
the parameter, such as 300 for a `uint8`, is `OutOfRange: ..`. A nil slice is `[]`. Two or more results are a list.

The driver for C answers a returned null pointer as `null`. It has no error answer of its own, except `OutOfRange: ..` and
`BadArgument: ..` for an argument that the parameter can't hold, such as a zero byte in a `const char *`. `record` leaves out
a case that crashes the original, as it does for every language.

The driver for Java answers `SimpleName: message` for an exception. A string with half of a surrogate pair is
`{"$utf16":[..]}`. Methods that share a name and a number of parameters are skipped.

A command that isn't ported exits with 70 and `not ported` on standard error. A server answers 501.

## tape.jsonl

One line for each case: `{"id":"0001","unit":"isleap","case":{..},"answer":{..}}`.

- Function: `case` and `answer` as above.
- Command: `{"args":["-l"],"stdin":BODY,"env":{}}` and `{"code":0,"stdout":BODY,"stderr":BODY}`.
- Server: `{"method":"GET","path":"/price/5","headers":{},"body":BODY}` and `{"status":200,"headers":{},"body":BODY}`.

`BODY` is `null`, `{"text":".."}` or `{"base64":".."}`. A file for `--cases` has only the `case` on each line, where a body may
also be a plain string, and a request may have `"json": VALUE` instead of a body. In headers, `authorization`, `cookie`, `set-cookie` and `x-api-key` are `"[redacted]"` unless
`--keep-secrets`.

## Comparing

JSON is compared as values: the order of keys doesn't matter, `1` and `1.0` differ, `1e3` and `1000.0` don't, and a missing key
differs from `null`. Everything else is compared byte for byte. A crash or a timeout is never equal to anything.

## States

| State | Needs |
|---|---|
| `todo` | not ported, or no check yet |
| `differs` | at least one case differs |
| `matches` | every case on the tape matches. What `try` finds goes on the tape, so it counts too |
| `proved` | the same, and a function in `proofs.json` that names the unit |

`evidence.json` has the SHA-256 of the tape, and `proofs.json` that of the `rules` folder. If either changed, the state falls back
and the tool says why. When `try` itself adds cases that differ, `evidence.json` moves on to
the new tape, where they count as not matching. The functions that decide this are in the crate `verdict`, with contracts of their own.

## proofs.json

Written only after Rattle accepted the crate **with proofs on**, never with `--unproved`:

```json
{"compiler":"3237c1496","source":"rattle/rules","sourceSha256":"..","functions":[{"name":"isleap","contract":"ensures ..","units":["isleap"]}]}
```

In `rules/src/lib.rt`, a line `// unit: NAME` above a function names the unit that it stands behind.

`sourceSha256` is the SHA-256 over the files of the folder in the order of their paths: for each, the path, a newline, the
SHA-256 of its content in hex and a newline.

## Colours of a unit

`proved` Mojave, `matches` Keratin, `differs` Alarm, `todo` a dashed outline. One segment of the rattle is one unit.
