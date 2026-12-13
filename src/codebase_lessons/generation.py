"""The four complete lesson formats shared by authors and the generation pipeline."""

from dataclasses import dataclass
from typing import Literal

Preset = Literal["microlearning", "shorts", "beginner", "deep-dive"]
Theme = Literal["graphite", "paper", "playful", "pastel", "neon", "minimal"]
DEFAULT_PRESET: Preset = "microlearning"


@dataclass(frozen=True)
class Format:
    duration: str
    description: str
    instructions: str
    speed: float
    theme: Theme


PRESETS: dict[Preset, Format] = {
    "microlearning": Format(
        "60-120", "One practical concept and a worked example",
        "Use 3 to 6 scenes. Open on a real decision and invite a guess. Trace one example "
        "as an energetic mentor. Reveal the answer before the final scene. Explain its "
        "meaning briefly, then close in the original units. Aim for 150 to 190 words.",
        speed=1.25, theme="paper",
    ),
    "shorts": Format(
        "30-60", "A fast vertical explainer with one takeaway",
        "Use 3 to 4 scenes and 100 to 145 words. Lead with a surprising result or a prediction, show the key step "
        "and give one takeaway. Use expressive delivery. For the narrow vertical frame keep "
        "headings under 28 characters, use at most 3 visual steps per scene and short labels.",
        speed=1.50, theme="playful",
    ),
    "beginner": Format(
        "120-180", "A guided introduction with terminology explained",
        "Use 4 to 7 scenes. Assume a new programmer. Define each unfamiliar term before using it, "
        "introduce one change at a time and walk through a small example. Use a gentle teacher "
        "voice, leave thinking pauses and recap the steps.",
        speed=1.0, theme="pastel",
    ),
    "deep-dive": Format(
        "180-300", "Detailed reasoning, branches and edge cases",
        "Use 6 to 10 scenes for an experienced developer. Explain how the parts interact, "
        "trace the decision points and compare supported edge cases. Keep technical terms precise. "
        "Close with the invariant and any limits supported by the evidence.",
        speed=1.15, theme="neon",
    ),
}

# Preserve synthesis keys for published lessons created before the new formats.
LEGACY_SPEEDS: dict[Preset, float] = {
    "microlearning": 1.0, "shorts": 1.08, "beginner": 0.95, "deep-dive": 1.0,
}
