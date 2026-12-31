---
name: rattle-anything
description: Port a function, a command or an HTTP server from any language to Rattle, and check it against the original with the rattle-anything CLI. Use when asked to move code to Rattle, or to check a Rattle port.
---

# Port to Rattle, and check it

The tool records the original and compares. You write the Rattle. A unit is done when `rattle-anything check` and
`rattle-anything try` both exit with 0, and not before.

## Before you start

- `command -v rattle-anything`. If it isn't there, ask the person before you install it: the release and its SHA-256 are in
  "Try it" of https://github.com/locflamedia/rattle-anything.
- Rattle and this tool run on x86-64 Linux with AVX2 only. On a Mac or on Windows, neither starts: work on a Linux machine or in
  a GitHub codespace. Once `init` has written the project, you can also edit the port anywhere, push, and read its workflow.
- Port the smallest thing that answers the request. One function is a good first port.
- Ask for a contract when a rule must not be wrong: money, limits, permissions. Most code needs none.

## Steps

1. `rattle-anything init function FILE NAME:TYPE,TYPE`, or `init command -- PROGRAM`, or `init server --url URL -- PROGRAM`.
   Give the real types. `any` generates noise. For text with a format, write cases and use `like`: `try` varies those.
2. Add cases that matter to `cases.jsonl`, one a line: real inputs, the edges in the code, and what must fail.
   `{"fn":"split","args":[100,3]}`, `{"args":["-l"],"stdin":"a\n"}`, `{"path":"/price/5"}`.
3. `rattle-anything record`, then `settle`. Something that changes by itself needs an ignore rule with a reason. Pin a clock or a
   seed in the original instead, if you can.
4. Read the original, and the tape for what it really does. Then write `rattle/port/src/main.rt`. It begins with
   `#![dialect(Rust)]`, so most Rust works. The library is smaller: there is no package manager, and no crate from crates.io.
5. `rattle/toolchain` once, then `rattle/build` and `rattle-anything check`. Fix the port, not the tape.
6. `rattle-anything try --count 500`. What differs is added to the tape. Fix, check, and try again with another seed.
   For a command it changes standard input only. If it says that it made nothing new, or the program reads files, write
   more cases with other arguments, and say that `try` added nothing.
7. For a contract: move the rule into `rattle/rules/src/lib.rt` as a small `#[total]` function on plain numbers, with
   `// unit: NAME` above it and `ensures` clauses that say what you mean. `rattle/prove` checks it.
8. `rattle-anything status`. Report its lines as they are.

## What often differs

- Division and remainder of negative numbers. Python rounds down, Rust and Rattle towards zero: `div_euclid`, `rem_euclid`.
- Integers that overflow, where the original has big ones, or wraps.
- `1` and `1.0`: JavaScript has one kind of number, Python and PHP two.
- Length and case of text: bytes, UTF-16 units, code points.
- Which of two errors comes first, and its exact message.
- A float made into an integer: infinities and huge values. Java stops at the smallest `long`, and a `floor` written by hand
  can wrap around there.
- Two arguments that look interchangeable and aren't. Keep the order in which the original handles them.
- A key that is twice in the JSON, a query that isn't UTF-8, an empty body.

## Never

- Edit the tape, delete a case, or add an ignore rule to get a pass. If a difference is fine, ask the person.
- Weaken a contract, add a `requires` that callers don't meet, or build with `--unproved` and say "proved".
- Say "identical" or "equivalent". Say what ran: "714 recorded and 1,783 new cases match, `isleap` is proved".
- Run someone else's `.rattle-anything/config.json` before you have read which programs it starts.
