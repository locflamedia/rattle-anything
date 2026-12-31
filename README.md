<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" width="520" alt="Rattle Anything">
  </picture>
</p>

<p align="center"><b>Move a web service to Rattle one endpoint at a time.</b></p>

[Rattle](https://github.com/anthropics/rattle) is a Rust-like language whose compiler checks proofs about your code. Rattle
Anything helps you move a running service into it. It records what the original answers over HTTP, replays the same requests
against the port, and tells you which endpoints match, which have a proved contract, and which are still on the original.

The original can be PHP, Node, Python or anything else that speaks HTTP. You or your coding agent write the port; this tool
translates nothing. It is written in Rattle itself, and runs with no account and no telemetry.

> Unofficial, and not affiliated with Anthropic. Rattle is a research preview that its authors say is unaudited and not for
> production. Treat a port the same way.

<p align="center"><img src="examples/shop-php/rattle.svg" width="760" alt="The example shop: seven routes, three of them proved"></p>

The figure is drawn by `rattle-anything status --svg` from [a PHP shop](examples/shop-php) and its port.

## Proved is not the same

The first port of that shop had a proved discount: for every total and percentage, `off + pay = total`. Replay still failed.

```text
POST /discount  $.off
  expected 20
  got      0
...
GET /slug  $.slug
  expected "raw"
  got      ""
  GET /slug?text=%FF%FEraw

79 of 81 requests match. 7 of 7 routes ported.
```

The request had `total` twice in its JSON. PHP keeps the last one, and the port's JSON library finds the first. The sum was
right, for the wrong order. The second difference was a query that isn't UTF-8, which the port dropped.

It works the other way round too: matching 27 recorded requests says nothing about the next one. So the tool reports both
and never adds them up.

## Try it

Rattle only compiles for x86-64 Linux, so the tool runs there too. There is no release yet: build it from a clone, with a
compiler that is downloaded and checked against its SHA-256.

```sh
src/template/common/rattle/toolchain /tmp/toolchain
TOOLCHAIN=/tmp/toolchain ./build
out/rattle-anything record --from http://localhost:8000
```

This listens on port 4100 and forwards to your service. Use the service through it for a while, then stop it. The rest is:

```sh
rattle-anything settle           # which fields change by themselves, such as a clock?
rattle-anything init             # writes rattle/ with a stub for each endpoint, and a GitHub workflow
rattle-anything replay --to http://127.0.0.1:4260
rattle-anything status --svg rattle.svg
rattle-anything front --old http://localhost:8000 --new http://127.0.0.1:4260
```

`front` is a front door for trying the port: endpoints that match go to it, and the rest go to the original.

The workflow that `init` writes does the slow part on GitHub: it proves your rules, builds the server and replays the tape. The
first run takes about 15 minutes, because it proves Rattle's own library, and later ones about 3. It downloads this tool from
release v0.1.0, so it can't run before that release exists.

Authorization headers and cookies are left off the tape. Bodies are not: record with test data, or read
`.rattle-anything/tape.jsonl` before you commit it.

## What each word means

| | |
|---|---|
| **proved** | Every recorded request matches, **and** Rattle proved the contract of the function behind the endpoint, for every input. |
| **matches** | Every recorded request matches: status, chosen headers and body. JSON is compared by value, and `1` is not `1.0`. |
| **differs** | At least one answer is different. |
| **old** | Not ported yet. |

If the tape or the rules change, these go back until you replay or prove again.

What nobody proves here: the HTTP layer, the code between it and your rules, and whether a contract says what you meant.
Rattle's front end is trusted, and [has known holes](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).
The compiler is [an unofficial build](src/template/common/rattle/toolchain) of Anthropic's source.

The part of this tool that calls two answers equal, or a route matching or proved, is [a small crate](verdict/src/lib.rt) with
contracts of its own. The rest of the tool is tested, not proved. To check that a pass means something, the example's workflow
plants three mistakes, one of them in that crate, and fails unless Rattle refuses all three.

## Is this for you?

It fits a small service with rules that must not be wrong, such as prices, fees and limits, where you want to keep the original
running while you move. It replays requests one by one and does not reset a database between them, so endpoints that write
need a test copy that starts from the same state.

To port one pure function, look at [fatihuzuntas/rattle-anything](https://github.com/fatihuzuntas/rattle-anything) or
[rattle-it](https://github.com/emregundogdu0/Rattle_Anything). To move to plain Rust, use
[Rust Anything](https://github.com/erkamyaman/rust-anything), which gave this project its idea.

## More

- [The file formats and rules](docs/contract.md)
- [The example, with its contracts](examples/shop-php)
- [The brand kit](docs/brand): source, colours and the script that draws it
- [Contributing](CONTRIBUTING.md)

Code under [MIT](LICENSE), brand kit under CC BY 4.0, other people's work in [NOTICE](NOTICE). Your port is yours.
