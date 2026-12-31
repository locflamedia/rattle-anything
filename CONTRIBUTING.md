# Contributing

Issues and pull requests are welcome, small ones most of all. For something large, open an issue first.

The tool is written in Rattle, which only compiles on x86-64 Linux. There:

```sh
src/template/common/rattle/toolchain
./build          # out/rattle-anything
./build --test   # the unit tests as well
test/commands    # every command on real originals; needs python3, node, php, ruby and curl
```

On any other machine, [open the repository in Codespaces](https://codespaces.new/locflamedia/rattle-anything), or push to your fork and let the `test` workflow do it. It takes about a minute. The `example` workflow proves
the contracts, and takes about three once Rattle's library is cached.

## Rules

1. [docs/contract.md](docs/contract.md) comes first. Change it before you change a file format, a command or a state.
2. A wrong pass is the worst bug here. A fix for one comes with a test that failed before it.
3. Never get a proof through by weakening a contract, adding a `requires`, or building with `--unproved`.
4. Say what you ran. "Not tested" is a fine answer, and a wrong "tested" isn't.

Work by a coding agent is welcome under the same rules, if you have read it yourself.

## Good places to start

- A driver for another language, in [src/drivers.rt](src/drivers.rt).
- A port of something real in `examples/`, with its original.
- An original that the tool handles badly. An issue with the case is enough.

By contributing you agree that your work is under the [MIT license](LICENSE).
