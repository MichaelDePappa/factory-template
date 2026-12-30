"""Convert an integer temperature in Celsius to Fahrenheit."""

import sys


def fahrenheit(celsius: int) -> float:
    return celsius * 9 / 5 + 32


if __name__ == "__main__":
    print(f"{fahrenheit(int(sys.argv[1])):.1f} F")
