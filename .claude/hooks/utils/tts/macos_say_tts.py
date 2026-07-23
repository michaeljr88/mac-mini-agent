#!/usr/bin/env python3
"""
macOS Say TTS Script

Uses the built-in macOS `say` command for local, offline text-to-speech.
No API keys, no network, no dependencies — works on any Mac instantly.

Usage:
- ./macos_say_tts.py                          # Uses default text
- ./macos_say_tts.py "Your custom text"       # Uses provided text
- ./macos_say_tts.py --voice Samantha "Text"  # Specify voice

Features:
- Zero dependencies — uses /usr/bin/say directly
- No API key required
- Instant playback (no network latency)
- Supports all macOS built-in voices
- Adjustable speech rate with --rate flag
"""

import os
import sys
import subprocess
import argparse


def list_voices():
    """List available macOS voices."""
    try:
        result = subprocess.run(
            ["say", "-v", "?"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.stdout.strip()
    except Exception:
        return None


def get_best_voice():
    """
    Pick the best available voice.
    Prefers high-quality English voices in this order:
    Samantha > Alex > Daniel > Karen > first available
    """
    preferred = ["Samantha", "Alex", "Daniel", "Karen", "Fiona", "Moira", "Veena"]
    try:
        result = subprocess.run(
            ["say", "-v", "?"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        available = set()
        for line in result.stdout.strip().split("\n"):
            # Voice lines look like: "Samantha            en_US    # Hello!"
            parts = line.split()
            if parts:
                available.add(parts[0])

        for voice in preferred:
            if voice in available:
                return voice
    except Exception:
        pass
    return None  # Use system default


def main():
    parser = argparse.ArgumentParser(description="macOS local text-to-speech")
    parser.add_argument(
        "text",
        nargs="*",
        help="Text to speak (or reads from stdin if no args)",
    )
    parser.add_argument(
        "--voice", "-v",
        default=None,
        help="Voice name (default: auto-select best available)",
    )
    parser.add_argument(
        "--rate", "-r",
        type=int,
        default=200,
        help="Speech rate in words per minute (default: 200)",
    )
    parser.add_argument(
        "--list-voices",
        action="store_true",
        help="List available voices and exit",
    )

    args = parser.parse_args()

    if args.list_voices:
        voices = list_voices()
        if voices:
            print(voices)
        else:
            print("❌ Could not list voices")
            sys.exit(1)
        return

    # Get text from arguments or stdin
    if args.text:
        text = " ".join(args.text)
    else:
        text = sys.stdin.read().strip()

    if not text:
        text = "Work complete."

    # Determine voice
    voice = args.voice or get_best_voice()

    # Build command
    cmd = ["say"]
    if voice:
        cmd.extend(["-v", voice])
    cmd.extend(["-r", str(args.rate)])
    cmd.append(text)

    try:
        subprocess.run(cmd, timeout=30, check=True)
    except subprocess.TimeoutExpired:
        print("❌ TTS timed out")
        sys.exit(1)
    except FileNotFoundError:
        print("❌ 'say' command not found — not running on macOS?")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"❌ TTS failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
