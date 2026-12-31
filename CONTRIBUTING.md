# Contributing

The tool is written in Rattle, which only compiles on x86-64 Linux. There:

```sh
src/template/common/rattle/toolchain /tmp/toolchain
export TOOLCHAIN=/tmp/toolchain
./build          # out/rattle-anything
./build --test   # the unit tests
test/commands    # every command against the PHP example; needs php and curl
```

On any other machine, push and let the `test` workflow do it. It takes under a minute.

Changes to `src/template/` or `examples/` are compiled and proved by the `example` workflow, so you can work on them from any
machine. A run takes about three minutes once Rattle's library is cached.

Three rules:

1. Change [docs/contract.md](docs/contract.md) before you change a file format or a state.
2. A wrong pass is the worst bug here. If you find a port that differs and still counts as `matches`, or a contract that
   counts as proved and isn't, open an issue with the tape line. A fix comes with a test that failed before it.
3. Never get a proof through by weakening a contract, adding a `requires`, or building with `--unproved`.
