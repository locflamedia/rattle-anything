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

You need x86-64 Linux with AVX2, because that is the only place where Rattle runs. Build the tool from a clone. The first
script downloads a compiler and checks its SHA-256.

```sh
git clone https://github.com/locflamedia/rattle-anything && cd rattle-anything
src/template/common/rattle/toolchain /tmp/toolchain
TOOLCHAIN=/tmp/toolchain ./build
export PATH=$PWD/out:$PATH
```

Then go to your own project. Pick the line that fits:

```sh
rattle-anything init function text.py                      # .py .js .ts .php .rb
rattle-anything init command -- python3 slug.py
rattle-anything init server --url http://127.0.0.1:8000 -- php -S 127.0.0.1:8000 index.php
```

This writes a Rattle project in `rattle/`, with a stub for each function. The rest is the same for all three:

```sh
rattle-anything record     # run the original, keep its answers on a tape
rattle-anything settle     # what changes by itself, such as a clock?
TOOLCHAIN=/tmp/toolchain rattle/build
rattle-anything check      # run the tape on the port
rattle-anything try        # new cases, on both
rattle-anything status
```

`check` names the unit, the place and the case:

```text
GET /shipping  $.fee
  expected 3500
  got      3501
  GET /shipping?grams=2001, and 3 more cases
```

## What it can check

| The original is | A case is | Compared | New cases with `try` |
|---|---|---|---|
| a function | its arguments, generated from their types or yours | the value or the error, and what it printed | yes |
| a command | arguments, standard input, environment | exit code, standard output, standard error | yes, from changed input |
| a server | an HTTP request, from a file or recorded through a proxy | status, chosen headers, body | no |

Functions need a small driver in their own language. Python, JavaScript, TypeScript, PHP and Ruby have one. For another
language, [the protocol](docs/contract.md#the-driver-protocol) is one line of JSON in and one out. Commands and servers need
nothing, whatever they are written in.

## Four answers

| | |
|---|---|
| **proved** | Every case matches, **and** Rattle proved a contract of the function behind it, for every input. |
| **matches** | Every case matches. |
| **differs** | At least one case doesn't. A crash and a timeout count as different. |
| **todo** | Not ported yet. |

If the tape or the rules change, these go back until you check or prove again.

A proof and a match are different things, and the tool never adds them up. The first port of
[the example shop](examples/shop-php) had a proved discount: for every total and percentage, `off + pay = total`. It still gave
a wrong answer to one recorded request, which had `total` twice in its JSON. PHP keeps the last one, and the port's JSON library
found the first. The sum was right, for the wrong order.

<p align="center"><img src="examples/shop-php/rattle.svg" width="760" alt="The example shop: seven units, three of them proved"></p>

The figure is drawn by `rattle-anything status --svg`.

## What nobody proves

- Cases that never ran, and code outside a contract: reading input, HTTP, printing.
- Whether a contract says what you meant.
- Rattle itself. Its front end is trusted, and [has known holes](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).
  It has no official binaries, so [the compiler here](src/template/common/rattle/toolchain) is an unofficial build of
  Anthropic's source, pinned by its SHA-256.
- Files, databases and mail that the original touches. `check` compares answers. A server that writes needs a test copy.

The part of this tool that calls two answers equal, or a unit matching or proved, is [a small crate](verdict/src/lib.rt) with
contracts of its own. The rest of the tool is tested, not proved. The example workflow also plants mistakes, one of them in that
crate, and fails unless Rattle refuses them all.

## Your data

The tool runs on your machine. The tape holds what went in and out of the original. `authorization`, cookies and `x-api-key` are
left off it, but bodies are not: record with test data, or read `.rattle-anything/tape.jsonl` before you commit it.

## Thanks

The idea is from [Rust Anything](https://github.com/erkamyaman/rust-anything), which does this for Rust, for many more languages
and with far more checks. If you don't need proofs, use that. The server template is [Rattle HTTP](https://github.com/omnet-systems/rattle-http)
by OMNET Systems. Others who port to Rattle: [fatihuzuntas/rattle-anything](https://github.com/fatihuzuntas/rattle-anything) and
[rattle-it](https://github.com/emregundogdu0/Rattle_Anything).

## More

[Formats and rules](docs/contract.md) · [Example](examples/shop-php) · [Brand kit](docs/brand) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md)

Code under [MIT](LICENSE), brand kit under CC BY 4.0, other people's work in [NOTICE](NOTICE). Your port is yours.
