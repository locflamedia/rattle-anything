# Security

Please report a vulnerability [in private](https://github.com/locflamedia/rattle-anything/security/advisories/new), not in an
issue. This is a spare-time project, so expect an answer in days, not hours. Only the latest release gets fixes.

What to know before you run it:

- `record`, `settle`, `check`, `try` and `front` start the programs that `.rattle-anything/config.json` names, with your rights
  and no sandbox. Read that file before you use someone else's project.
- The tape holds the inputs and outputs of the original. Some headers are left off, bodies are not.
- The proxy and the front door listen on 127.0.0.1 only, and are for testing.
- The tool is built with `--unproved`, and calls libc to start programs. Only the crate `verdict` is proved.
