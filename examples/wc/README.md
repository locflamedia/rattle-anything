# GNU `wc`

The original is `wc` of coreutils 9.4, in the C locale. The port has `-l`, `-w` and `-c`, alone and together, their long names,
files, `-`, the line with the total, the width of the columns, and the messages for a missing file and a wrong option.

```sh
TOOLCHAIN=/tmp/toolchain ../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

`-m`, `-L`, `--files0-from`, `--total`, `--help` and `--version` answer "not ported".

Nothing here is proved, so every unit is `matches`. `try` changes the standard input of the recorded cases: that is how it found
that `wc` doesn't count a word without a printable ASCII character.
