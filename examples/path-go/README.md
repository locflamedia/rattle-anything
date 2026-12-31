# Go's `path`

The original is the `path` package of Go 1.25's standard library. The tool started from

```sh
rattle-anything init function --go-package path Base:like Clean:like Dir:like Ext:like IsAbs:str Join:like Match:like,like Split:like
```

`cases.jsonl` has the calls in the tables of Go's `path_test.go` and `match_test.go`.

```sh
../../src/template/common/rattle/build rattle
rattle-anything record && rattle-anything check && rattle-anything try --count 500
```

Nothing here is proved: all eight functions are compared with the original only.

The port is a translation of `path`, and the cases come from its tests. Both are under [Go's BSD licence](LICENSE-go).
