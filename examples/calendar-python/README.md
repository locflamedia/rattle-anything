# Four functions of Python's `calendar`

The original is the `calendar` module that comes with Python 3.12. The tool started from

```sh
rattle-anything init function --python-module calendar isleap:int leapdays:int,int weekday:int,int,int monthrange:int,int
```

and `cases.jsonl` adds 94 calls to the generated ones.

```sh
TOOLCHAIN=/tmp/toolchain ../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

| Unit | Proved for every input |
|---|---|
| `isleap` | a year is a leap year exactly when 4 divides it, unless 100 does and 400 doesn't |
| `monthrange` | 30 days for April, June, September and November, 28 or 29 for February, never outside 28 to 31. Not the weekday. |
| `weekday`, `leapdays` | nothing: compared with the original only |

The proofs are about a year's remainder by 400, as a natural number. `rem_euclid(400)` in the port, which makes that number from a
negative year, is outside them.

An integer beyond 64 bits answers "not ported", where Python would go on. The generated ones stay below 2^53.
