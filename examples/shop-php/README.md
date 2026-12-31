# A PHP shop, moved to Rattle

`index.php` is the original: six endpoints in one file. `rattle/` is its port, `requests.jsonl` holds the 86 requests
that compare them. The workflow [example.yml](../../.github/workflows/example.yml) runs all of it on every change.

```sh
php -S 127.0.0.1:8000 index.php
rattle-anything record --from http://127.0.0.1:8000 --requests requests.jsonl
rattle-anything settle --write
rattle-anything replay --to http://127.0.0.1:4260
```

| Endpoint | In `rattle/` | Proved for every input |
|---|---|---|
| `GET /price/:n` | `rules::price` | the total is exactly `cents * qty`; it refuses only what is out of range |
| `POST /discount` | `rules::discount` | `off + pay = total`; `off` is rounded down to a whole cent; it refuses only what is out of range |
| `GET /shipping` | `rules::shipping` | the fee follows `specs.fee`, and a heavier parcel never ships for less |
| `GET /slug`, `GET /health`, `GET /now` | `port/src/main.rt` | nothing: compared with the original only |

The workflow also plants two mistakes here and fails unless Rattle refuses both: a discount that is not taken off, and a
2 kg parcel that ships for less than a 500 g one.
