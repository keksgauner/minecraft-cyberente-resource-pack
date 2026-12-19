"""Generates the car horn sounds of the CyberEnte plugin (vehicle.json "packSound").

Every horn is synthesized from sine partials (no recordings, no licences), written as mono WAV and
converted to Ogg Vorbis with ffmpeg. Mono matters: Java only plays mono sounds positionally.

Writes:
  java/assets/cyberente/sounds/vehicle/horn/<name>.ogg   + java/assets/cyberente/sounds.json
  bedrock/sounds/vehicle/horn/<name>.ogg                 + bedrock/sounds/sound_definitions.json

Sound IDs: cyberente:vehicle/horn.<name> (Java event vehicle/horn.<name> in namespace cyberente; Geyser passes the
Java ID unchanged to Bedrock, so the Bedrock definition has the same name).

Usage (from the repository root): python3 -I scripts/generate_sounds.py
Needs ffmpeg with libvorbis. Only the Python standard library otherwise.
"""

import json
import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA_SOUNDS = ROOT / "java" / "assets" / "cyberente" / "sounds"
BEDROCK_SOUNDS = ROOT / "bedrock" / "sounds"

# Sound events are named after the plugin command /vehicle: cyberente:vehicle/horn.<name>
EVENT_PREFIX = "vehicle/horn."
# Folder of the .ogg files below sounds/
FOLDER = "vehicle/horn"

RATE = 44100
# Peak level of every sound (about -1 dBFS)
PEAK = 0.89
# Ogg Vorbis quality (0-10)
QUALITY = "5"
# Bedrock: distance at which a sound fades out completely (Java uses 16 blocks per volume)
BEDROCK_MAX_DISTANCE = 48.0


# region Building blocks
def silence(seconds):
    return [0.0] * int(seconds * RATE)


def mix(target, source, start_seconds, gain=1.0):
    """Adds source into target from start_seconds on (target grows if needed)."""
    start = int(start_seconds * RATE)
    end = start + len(source)
    if end > len(target):
        target.extend([0.0] * (end - len(target)))
    for i, value in enumerate(source):
        target[start + i] += value * gain
    return target


def envelope(n, attack, release):
    """Linear attack, flat, linear release (all in seconds)."""
    a = max(1, int(attack * RATE))
    r = max(1, int(release * RATE))
    out = []
    for i in range(n):
        level = 1.0
        if i < a:
            level = i / a
        if i > n - r:
            level = min(level, max(0.0, (n - i) / r))
        out.append(level)
    return out


def brass(freq_at, seconds, harmonics=12, rolloff=1.0, drive=1.6, attack=0.02, release=0.05):
    """A horn-like tone: harmonic partials with 1/n^rolloff, soft clipped for a buzzy edge.

    freq_at(t) gives the frequency at time t (for glides and bends).
    """
    n = int(seconds * RATE)
    env = envelope(n, attack, release)
    phase = 0.0
    out = []
    norm = sum(1.0 / k**rolloff for k in range(1, harmonics + 1))
    for i in range(n):
        f = freq_at(i / RATE)
        phase += 2 * math.pi * f / RATE
        value = 0.0
        for k in range(1, harmonics + 1):
            if k * f >= RATE / 2:
                break
            value += math.sin(k * phase) / k**rolloff
        out.append(math.tanh(drive * value / norm) * env[i])
    return out


def chord(freqs, seconds, **kwargs):
    """Several brass tones at once, slightly detuned against each other like separate horns."""
    out = []
    for f in freqs:
        mix(out, brass(lambda t, f=f: f, seconds, **kwargs), 0, 1.0 / len(freqs))
    return out


def echo(samples, delay, feedback, repeats):
    """A few fading repeats (cheap room/harbour echo)."""
    out = list(samples)
    gain = 1.0
    for r in range(1, repeats + 1):
        gain *= feedback
        mix(out, samples, delay * r, gain)
    return out


def lowpass(samples, cutoff):
    """One-pole low-pass, takes the harshness off the clipped tones."""
    alpha = 1 - math.exp(-2 * math.pi * cutoff / RATE)
    out = []
    y = 0.0
    for x in samples:
        y += alpha * (x - y)
        out.append(y)
    return out


def normalize(samples):
    peak = max(abs(s) for s in samples) or 1.0
    return [s * PEAK / peak for s in samples]


# endregion


# region The horns
def classic():
    """Car horn "möp möp": two tones a major third apart (like twin car horns), two short honks."""
    honk = chord([415.0, 523.0], 0.2, harmonics=14, rolloff=0.9, drive=2.2, attack=0.01, release=0.03)
    out = silence(0.0)
    mix(out, honk, 0.0)
    mix(out, honk, 0.25)
    return lowpass(out, 5000)


def melody():
    """La Cucaracha on a musical air horn: C C C F A, twice, the last A held (same notes and ticks as the
    note block version in the plugin, 1 tick = 0.05 s)."""
    c, f, a = 523.25, 698.46, 880.0
    phrase = [(c, 3), (c, 3), (c, 3), (f, 6), (a, 9), (c, 3), (c, 3), (c, 3), (f, 6), (a, 12)]
    out = silence(0.0)
    start = 0.0
    for i, (freq, ticks) in enumerate(phrase):
        last = i == len(phrase) - 1
        length = ticks * 0.05 - (0.0 if last else 0.015)
        tone = brass(
            lambda t, f=freq: f, length, harmonics=10, rolloff=1.1, drive=1.8, attack=0.01,
            release=0.2 if last else 0.04,
        )
        mix(out, tone, start)
        start += ticks * 0.05
    return lowpass(out, 6000)


def siren():
    """German Martinshorn: a' (440 Hz) and d'' (587 Hz), 0.6 s each, twice, with short glides between."""
    low, high, tone, glide = 440.0, 587.33, 0.6, 0.04
    cycles = 2

    def freq_at(t):
        position = t % (2 * tone)
        target = low if position < tone else high
        other = high if position < tone else low
        into = position % tone
        if t >= glide and into < glide:
            return other + (target - other) * into / glide
        return target

    out = brass(freq_at, 2 * tone * cycles, harmonics=10, rolloff=0.8, drive=2.5, attack=0.03, release=0.08)
    return lowpass(echo(out, 0.09, 0.25, 2), 4500)


def truck():
    """Truck air horn: a low, buzzy chord that bends up at the start, two blasts."""

    def blast():
        out = []
        for f in (155.6, 196.0, 233.1):
            bend = lambda t, f=f: f * (0.94 + 0.06 * min(1.0, t / 0.06))
            mix(out, brass(bend, 0.45, harmonics=24, rolloff=0.7, drive=3.0, attack=0.02, release=0.06), 0, 1 / 3)
        return out

    out = silence(0.0)
    mix(out, blast(), 0.0)
    mix(out, blast(), 0.5)
    return lowpass(echo(out, 0.12, 0.2, 2), 3500)


def bell():
    """Bicycle bell "ring ring": a struck metal dome (inharmonic partials, two close ones beating),
    the striker hits several times quickly per ring."""
    partials = [(2350.0, 1.0, 0.55), (2368.0, 0.8, 0.5), (5820.0, 0.35, 0.25), (5861.0, 0.3, 0.22), (9310.0, 0.12, 0.1)]
    length = 1.2

    def strike():
        n = int(length * RATE)
        fade = envelope(n, 0.001, 0.15)
        out = []
        for i in range(n):
            t = i / RATE
            value = sum(a * math.exp(-t / decay) * math.sin(2 * math.pi * f * t) for f, a, decay in partials)
            out.append(value * fade[i])
        return out

    hit = strike()
    out = silence(0.0)
    for ring in (0.0, 0.3):
        for k in range(4):
            mix(out, hit, ring + k * 0.035, 1.0 if k == 0 else 0.55)
    return out


def boat():
    """Ship's horn: a very deep tone with its fifth, slow start, long blast, echo over the water."""
    seconds = 2.2

    def tone(f):
        bend = lambda t: f * (0.97 + 0.03 * min(1.0, t / 0.25))
        return brass(bend, seconds, harmonics=30, rolloff=0.85, drive=2.2, attack=0.18, release=0.35)

    out = []
    mix(out, tone(73.4), 0, 0.6)
    mix(out, tone(110.0), 0, 0.4)
    # Slow wobble of the air column
    rng = random.Random(7)
    wobble_phase = rng.random() * 2 * math.pi
    out = [s * (0.92 + 0.08 * math.sin(2 * math.pi * 3.1 * i / RATE + wobble_phase)) for i, s in enumerate(out)]
    return lowpass(echo(out, 0.35, 0.3, 3), 2200)


HORNS = {
    "classic": classic,
    "melody": melody,
    "siren": siren,
    "truck": truck,
    "bell": bell,
    "boat": boat,
}
# endregion


def write_wav(path, samples):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        frames = b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples)
        out.writeframes(frames)


def to_ogg(wav, ogg):
    ogg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-i", str(wav),
            "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
            "-c:a", "libvorbis", "-q:a", QUALITY, str(ogg),
        ],
        check=True,
    )


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")


def main():
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found (needed for Ogg Vorbis)")
    java_events = {}
    bedrock_definitions = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, build in HORNS.items():
            samples = normalize(build())
            wav = Path(tmp) / f"{name}.wav"
            write_wav(wav, samples)
            to_ogg(wav, JAVA_SOUNDS / FOLDER / f"{name}.ogg")
            (BEDROCK_SOUNDS / FOLDER).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(JAVA_SOUNDS / FOLDER / f"{name}.ogg", BEDROCK_SOUNDS / FOLDER / f"{name}.ogg")
            java_events[f"{EVENT_PREFIX}{name}"] = {
                "sounds": [{"name": f"cyberente:{FOLDER}/{name}"}],
            }
            bedrock_definitions[f"cyberente:{EVENT_PREFIX}{name}"] = {
                "category": "neutral",
                "max_distance": BEDROCK_MAX_DISTANCE,
                "sounds": [{"name": f"sounds/{FOLDER}/{name}", "load_on_low_memory": True}],
            }
            print(f"{EVENT_PREFIX}{name}: {len(samples) / RATE:.2f} s")
    write_json(ROOT / "java" / "assets" / "cyberente" / "sounds.json", java_events)
    write_json(
        BEDROCK_SOUNDS / "sound_definitions.json",
        {"format_version": "1.20.20", "sound_definitions": bedrock_definitions},
    )


if __name__ == "__main__":
    main()
