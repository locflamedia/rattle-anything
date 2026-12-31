<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" width="520" alt="Rattle Anything">
  </picture>
</p>

<p align="center"><b>Check a Rattle port against the program it replaces.</b></p>

<p align="center">
<a href="https://github.com/locflamedia/rattle-anything/actions/workflows/test.yml"><img src="https://github.com/locflamedia/rattle-anything/actions/workflows/test.yml/badge.svg" alt="test"></a>
<a href="https://github.com/locflamedia/rattle-anything/actions/workflows/example.yml"><img src="https://github.com/locflamedia/rattle-anything/actions/workflows/example.yml/badge.svg" alt="example"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-17200F" alt="MIT license"></a>
<a href="src"><img src="https://img.shields.io/badge/written_in-Rattle-8DA83F" alt="Written in Rattle"></a>
</p>

[Rattle](https://github.com/anthropics/rattle) is a Rust-like language whose compiler checks proofs about your code. Rattle
Anything is for moving something you already have into it: **a function, a command or a server**, in any language. It records
what the original does, runs the same cases through your port, tries new ones, and shows you where the two differ.

You or your coding agent write the port. The tool translates nothing, has no account and sends nothing anywhere. It is written
in Rattle itself.

> Unofficial, and not affiliated with Anthropic. Rattle is a research preview that its authors say is unaudited and not for
> production. Treat a port the same way.

## Try it

**In your browser.** This opens a Linux machine at GitHub with the compiler and the tool on it. It uses the free hours of your
GitHub account, so stop it when you are done.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/locflamedia/rattle-anything?quickstart=1)

**On your own machine.** Rattle runs on x86-64 Linux with AVX2 only, and so does this tool. You need `curl`, `git`, `zstd` and, for
the example, `python3`.

```sh
curl -fsSLO https://github.com/locflamedia/rattle-anything/releases/download/v0.1.3/rattle-anything-x86_64-linux
curl -fsSL https://github.com/locflamedia/rattle-anything/releases/download/v0.1.3/SHA256SUMS | sha256sum --check
install -D rattle-anything-x86_64-linux ~/.local/bin/rattle-anything
export PATH=$HOME/.local/bin:$PATH
```

Now find a mistake. The example is a Python function for the fee on a late library book, and a port of it to Rattle.

```sh
mkdir ~/first-port && cd ~/first-port
rattle-anything init example
rattle-anything record      # run the Python, keep its answers on a tape
rattle/toolchain            # once: download a Rattle compiler, checked against its SHA-256
rattle/build                # compile the port
rattle-anything check       # run the tape on the port
```

```text
late_fee  $
  expected 0
  got      50
  late_fee(3)
```

The third day should be free. Rattle can prove that this port never asks for more than 500 cents, and that is true. It is still
wrong. Fix it, and try cases that nobody recorded as well:

```sh
sed -i 's/days < 3/days <= 3/' rattle/rules/src/lib.rt
rattle/build
rattle-anything check
rattle-anything try
```

## Your own code

Go to your project, and pick the line that fits:

```sh
rattle-anything init function text.py                      # .py .js .ts .php .rb .go .c .java
rattle-anything init command -- python3 slug.py
rattle-anything init server --url http://127.0.0.1:8000 -- php -S 127.0.0.1:8000 index.php
```

Go, C and Java are not in release 0.1.3. Until the next one, build the tool from this repository with `./build`.

This writes a Rattle project in `rattle/`, with a stub for each function, and a workflow that proves, builds and checks it on
GitHub. Then `record`. `rattle-anything settle` finds what changes by itself, such as a clock. Write the port in
`rattle/port/src/main.rt`, and repeat `rattle/build`, `check` and `try` until they agree. `rattle/prove` checks the contracts in
`rattle/rules`: it needs `gcc` and 16 GB of memory, and its first run takes about 15 minutes. `status` shows where you are.

For a command, `check` prints each difference as a line that you can paste into bash in the project folder: it runs the original
with the same arguments and standard input. It shows the first case of each difference, and `check --all` shows every one. `try`
makes new cases only by changing the standard input that recorded cases have, so for a program that reads files there is nothing
new to make: add cases to `cases.jsonl`.

## What it found

These are the first versions of the ports in [examples](examples), and what the tool said about them.

**npm's `semver`.** All 38 functions, 1,900 lines. The port gave the right answer to the 11,083 calls that semver's own tests make,
and to 265,759 new ones. Then `try` found this, and it was the port that was wrong:

```text
intersects  $
  expected false
  got      true
  intersects("0.02.00.1", "*", true), and 1 more case
```

`0.02.00.1` is a prerelease in semver's loose syntax. semver says that `*` intersects it, but not that it intersects `*`. The port had
made the two sides equal, and nothing in semver's tests has a prerelease on the left of `*`.

**Python's `calendar`.** The rule for leap years was proved at the first try. `leapdays`, which uses the same rule, was wrong:
Rattle rounds a division towards zero, and Python rounds it down.

```text
leapdays  $
  expected 194
  got      193
  leapdays(-401, 400), and 48 more cases
```

**GNU `wc`.** The port took every byte that isn't a space as part of a word. In the C locale, `wc` starts a word only at a
printable ASCII character.

```text
wc  stdout line 1
  expected " 2  2 31"
  got      " 2  4 31"
  printf %b 'Đường Láng\n日本語 😀\n' | env LC_ALL=C wc
  and 2 more cases
```

**A shop in PHP.** A discount was proved to add up: for every total and percentage, `off + pay = total`. It still gave a wrong answer
to a request with `total` twice in its JSON. PHP keeps the last one, and the port's JSON library found the first. The sum was
right, for the wrong order.

After the fixes:

| Example | Original | On the tape | New cases from `try` | Proved |
|---|---|---:|---:|---|
| [semver-js](examples/semver-js) | 38 functions of npm's semver 7.8.6 | 11,083 / 11,083 | 14,876 / 14,876 | the three numbers in `compare`, `inc`, `diff` |
| [calendar-python](examples/calendar-python) | 4 functions of CPython 3.12 | 714 / 714 | 1,783 / 1,783 | `isleap`, days of a month |
| [wc](examples/wc) | GNU coreutils 9.4 | 73 / 73 | 466 / 466 | nothing |
| [path-go](examples/path-go) | 8 functions of Go 1.25's `path` | 239 / 239 | 1,685 / 1,685 | nothing |
| [levenshtein-c](examples/levenshtein-c) | `levenshtein` of levenshtein.c | 170 / 170 | 435 / 435 | nothing |
| [pluscode-java](examples/pluscode-java) | 8 static methods of Open Location Code | 804 / 804 | 2,766 / 2,766 | nothing |
| [shop-php](examples/shop-php) | 6 HTTP endpoints | 86 / 86 | not for servers | price, discount, shipping |

[The workflow](.github/workflows/example.yml) runs all of this on every change.

**Someone else's `ripgrep`.** A Rattle port marked `"proved": true` finds 8,690 of the 50,694 word characters from U+0080 to
U+FFFF with `\w`. ripgrep finds all of them. [The write-up](https://beru.io.vn/blog/rattle-port-marked-proved-wrong-search-results)
has the commands and the cause, which is one line.

## What it can check

| The original is | A case is | Compared | New cases with `try` |
|---|---|---|---|
| a function | its arguments, generated from their types or yours | the value or the error, and what it printed | yes |
| a command | arguments, standard input, environment | exit code, standard output, standard error | only by changing standard input, never arguments |
| a server | an HTTP request, from a file or recorded through a proxy | status, chosen headers, body | no |

Functions need a small driver in their own language. Python, JavaScript, TypeScript, PHP, Ruby, Go, C and Java have one. For another
language, [the protocol](docs/contract.md#the-driver-protocol) is one line of JSON in and one out. Commands and servers need
nothing, whatever they are written in.

In Go a unit is an exported function of a package, so the file has to be in a module, and not in `package main`. A returned
`error` and a panic are the error answer. Parameters and results may be booleans, integers, floats, strings, `[]byte` and
slices of these. `init` names every function it skips, and why.

In C a unit is a function of one `.c` file that isn't `static`, and `gcc` has to be installed. It may take booleans, integers,
`float`, `double` and `const char *`, and return these, `char *` or nothing. A crash is reported as one. A call whose answer
comes from undefined behaviour is no reference for a port: the next compiler may answer something else.

In Java a unit is a `public static` method of the class in the file, and a JDK has to be installed. It may take and return
primitives, `String`, `byte[]`, `Boolean`, `Integer`, `Long`, `Double` and arrays of these. Methods that share a name are
called `name/2`, by the number of parameters. An exception is the error answer. An `Error`, such as a stack that overflows,
is a crash.

Random text is no use to a function that wants a version or a date. Give such an argument the type `like` in `config.json`, and
`try` puts new ones together from the calls on your tape.

## Four answers

| | |
|---|---|
| **proved** | Every case matches, **and** Rattle proved a contract of the function behind it, for every input. |
| **matches** | Every case matches. |
| **differs** | At least one case doesn't. A crash and a timeout count as different. |
| **todo** | Not ported yet. |

If the tape or the rules change, these go back until you check or prove again. What `try` finds shows as **differs** at once.

A proof and a match are different things, and the tool never adds them up. `monthrange` is proved for the number of days in a
month, and only compared for the weekday that it starts on. `status` says which contract stands behind a unit.

<p align="center"><img src="examples/shop-php/rattle.svg" width="760" alt="The example shop: seven units, three of them proved"></p>

`rattle-anything status --svg` draws this for your port. Each unit is a segment of the rattle.

## With a coding agent

For Claude Code, install the plugin with `claude plugin install rattle-anything --marketplace locflamedia/rattle-anything`. Then ask,
in your project: "Port `slugify` in text.py to Rattle, and check it against the original."

For another agent, point it at [skills/rattle-anything/SKILL.md](skills/rattle-anything/SKILL.md). The skill says how to port with this
tool, and what an agent must not do to get a pass.

## What nobody proves

- Cases that never ran, and code outside a contract: reading input, HTTP, printing.
- Whether a contract says what you meant.
- Rattle itself. Its front end is trusted, and [has known holes](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).
  It has no official binaries, so [the compiler here](src/template/common/rattle/toolchain) is an unofficial build of
  Anthropic's source, pinned by its SHA-256.
- Files, databases and mail that the original touches. `check` compares answers. A server that writes needs a test copy.

The part of this tool that calls two answers equal, or a unit matching or proved, is [a small crate](verdict/src/lib.rt) with
contracts of its own. The rest of the tool is tested, not proved. The example workflow also plants five mistakes, one of them in
that crate, and fails unless Rattle refuses them all.

## Your data

The tool runs on your machine. The tape holds what went in and out of the original. `authorization`, cookies and `x-api-key` are
left off it, but bodies are not: record with test data, or read `.rattle-anything/tape.jsonl` before you commit it.

## Thanks

The idea is from [Rust Anything](https://github.com/erkamyaman/rust-anything), which does this for Rust, for many more languages
and with far more checks. If you don't need proofs, use that. The server template is [Rattle HTTP](https://github.com/omnet-systems/rattle-http)
by OMNET Systems. Others who port to Rattle: [fatihuzuntas/rattle-anything](https://github.com/fatihuzuntas/rattle-anything) and
[rattle-it](https://github.com/emregundogdu0/Rattle_Anything).

## More

[Formats and rules](docs/contract.md) · [Examples](examples) · [Brand kit](docs/brand) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md)

Code under [MIT](LICENSE), brand kit under CC BY 4.0, other people's work in [NOTICE](NOTICE). Your port is yours.
