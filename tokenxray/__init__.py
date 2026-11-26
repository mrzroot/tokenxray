"""tokenxray — Context-Window Profiler & Context-Rot Detector for AI coding agents."""

__version__ = "1.0.0"

from .analyzer import analyze_transcript, generate_compact_rules
from .parser import load_transcript

__all__ = ["__version__", "analyze_transcript", "generate_compact_rules", "load_transcript"]
