---
name: design-principles
description: Preserve the temperature converter's input, output and offline execution contracts.
---

# Design principles

- The CLI accepts one integer Celsius argument. Keep the conversion function pure and return a float.
- Use Python 3.11 or later and the standard library so the example runs offline.
- Write one line of Fahrenheit output with one digit after the decimal. Keep diagnostics off standard output.
- Exercise the executable in a fresh process and fail the check if the exit status, output or diagnostics differ.
