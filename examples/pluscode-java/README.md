# Plus codes in Java

The original is `OpenLocationCode.java` of [Open Location Code](https://github.com/google/open-location-code) at commit
`448c1cb`, unchanged. The port has the eight static methods that take and return plain values: `encode` with two and three
arguments, `isValidCode`, `isShortCode`, `isFullCode`, `isFull`, `isShort` and `isPadded`. `decode`, which returns an object,
and the other methods of an object are not in it. The tool started from

```sh
rattle-anything init function OpenLocationCode.java
```

and then the codes got the type `like` in `config.json`. `cases.jsonl` has the 492 calls made from the project's
`encoding.csv` and `validityTests.csv`.

```sh
../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

The first version of the port had its own `floor`. `check` found that it was wrong for a longitude below the smallest `long`,
where it wrapped around to the largest:

```text
encode/2  $
  expected "76CVF9QG+XC"
  got      "76CVF9QG+X9"
  encode/2(18.49, {"$float":"-inf"}), and 6 more cases
```

After the fix all 804 recorded cases match, and 107,826 new ones from `try` with seeds 1 to 5.

Nothing here is proved: the methods are compared with the original only.

The port is a translation of `OpenLocationCode.java`, which is under the
[Apache License 2.0](LICENSE-open-location-code).
