"""One preset selector for interactive and scripted course creation."""

import argparse

from .generation import DEFAULT_PRESET, PRESETS, Preset


def add_preset(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--preset", choices=PRESETS, help="Choose a complete lesson format")


def list_presets() -> None:
    for index, (name, spec) in enumerate(PRESETS.items(), 1):
        shape = "9:16" if name == "shorts" else "16:9"
        print(f"{index}. {name:<14} {spec.duration:>7}s  {shape}  {spec.speed:.2f}x  {spec.theme:<8}  {spec.description}")


def choose_preset() -> Preset:
    list_presets()
    while True:
        answer = input(f"Lesson format [{DEFAULT_PRESET}]: ").strip().lower()
        if not answer:
            return DEFAULT_PRESET
        for index, name in enumerate(PRESETS, 1):
            if answer in (str(index), name):
                return name
        print("Enter a preset name or a number from 1 to 4.")
