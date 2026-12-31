# npm's `semver`

The original is [semver](https://github.com/npm/node-semver) 7.8.6, which npm uses to choose versions. The port has all 38
functions that it exports, in about 1,900 lines of Rattle. It doesn't have the classes `SemVer`, `Range` and `Comparator` or the
command line.

```sh
npm ci --ignore-scripts
../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

`cases.jsonl` has the 11,083 different calls that semver's own tests make with plain values. Calls with an object of one of the
classes, a function or `undefined` in the middle are not in it. `try` makes new calls out of pieces of these.

| Unit | Proved for every input |
|---|---|
| `compare` | The answer for major, minor and patch is the order of the three numbers, major first. Not how two prereleases compare. |
| `inc` | The three numbers go up, or stay if a prerelease becomes its release. `major` gives `x.0.0`, `minor` leaves major alone, `patch` leaves both alone. Not what happens to the prerelease. |
| `diff` | It says `minor` only if major is the same, `patch` only if minor is too, and `prerelease` only if all three are. |

The other 35 are compared with the original only. That goes for all that reads text: versions, ranges and options.

- Rattle's library has no regular expressions, so [regex.rt](rattle/port/src/regex.rt) runs the ones from semver's `re.js`.
- The port keeps what looks odd in the original. `intersects("1.0.0-beta", "*")` is `false`, and `intersects("*", "1.0.0-beta")` is
  `true`. `compare` finds `1.0.0-9007199254740993` and `1.0.0-9007199254740992` equal, as both are the same number in JavaScript.
- A number beyond 64 bits given to `compareIdentifiers`, or a list with something else than texts, answers "not ported".

The port is a translation of semver, which is under the [ISC License](LICENSE-semver).
