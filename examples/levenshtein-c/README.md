# `levenshtein.c`

The original is `levenshtein` of [levenshtein.c](https://github.com/wooorm/levenshtein.c) at commit `ca084af`, the edit
distance of two strings. `levenshtein.c` and `levenshtein.h` are unchanged. The tool started from

```sh
rattle-anything init function levenshtein.c levenshtein
```

`cases.jsonl` has the 22 calls of the project's `test.c`.

```sh
../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

The first version of the port counted characters. All of the project's own tests are in ASCII, and `check` found the
difference on the generated cases:

```text
levenshtein  $
  expected 16
  got      7
  levenshtein("", "😀👍🏽3.14"), and 129 more cases
```

C counts bytes. After the fix all 170 recorded cases match, and 17,483 new ones from `try` with seeds 1 to 5.

Nothing here is proved: it is compared with the original only. `levenshtein_n`, which takes the lengths, is left out,
because a length that is wrong makes C read outside the string.

The port is a translation of `levenshtein.c`, which is under the [MIT License](LICENSE-levenshtein).
