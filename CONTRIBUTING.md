# Contributing a measurement

1. [Build the suite](README.md#run-the-suite) once. Save the source revision, compiler flags and binary SHA-256.
2. Record device model, kernel config, base page size, scheduler, governor, filesystem, charging state and starting temperature when available.
3. For a direct comparison, use the [matched test protocol](config/COMPARISON.md#performance-tests). Run both orders with three repetitions per visit. Preserve the complete series, including failures and regressions.
4. Submit the JSON under `results/<board>/` with a short description of conditions. Remove personal paths, hostnames and display identifiers first.

Keep the Lenovo reference records separate. A new board needs its own baseline. For changes to figures or tables, follow the [regeneration guide](results/METHODS.md#rebuild-the-publication).
