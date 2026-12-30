---
name: project-goals
description: Check conversion correctness and the temperature CLI's visible output.
---

# Project goals

1. Preserve the freezing and boiling points of water and the crossover at minus forty. Run the unit tests through `scripts/verify.sh`.
2. Accept integer Celsius inputs and return floating point Fahrenheit values. The type check inspects the function signature and four return values.
3. Print a stable result for shell users. The live check exercises two separate processes, including a negative argument.

## Running the CLI

Run `python3 factory/examples/temperature/temperature.py 25`. Expect one line containing `77.0 F` and exit code zero. The command leaves no persistent data. The full gate runs all four checks.
