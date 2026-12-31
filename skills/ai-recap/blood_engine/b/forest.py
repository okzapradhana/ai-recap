from scipy.io.wavfile import read, write
from scipy.signal import butter, sosfilt, resample_poly
import numpy as np
from math import gcd
from pathlib import Path
from recap import profile

sr = 48000
t = np.arange(int(53.0 * sr)) / sr
rng = np.random.default_rng(2026)


def ramp(a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def noise(a, b):
    x = sosfilt(
        butter(3, [a, b], fs=sr, btype="band", output="sos"), rng.normal(size=len(t))
    )
    return x / np.std(x)


def put(buf, at, signal, pan):
    i = int(at * sr)
    n = min(len(signal), len(t) - i)
    buf[i : i + n] += signal[:n, None] * np.sqrt([1 - pan, pan])


air = 0.84 + 0.28 * np.sin(t * 2.3) + 0.26 * np.sin(t * 0.83)
audio = np.stack(
    [(noise(80, 500) * 0.017 + noise(700, 4400) * 0.008) * air for _ in range(2)], 1
)
for at in [
    0.54,
    1.47,
    3.19,
    5.2,
    6.1,
    9.53,
    11.65,
    12.08,
    22.9,
    24.0,
    26.4,
    27.9,
    28.6,
    45.49,
    48.6,
    51.4,
    52.3,
]:
    for j in range(2):
        length = rng.uniform(0.097, 0.23)
        u = t[: int(length * sr)] / length
        call = np.sin(
            6.283
            * length
            * (rng.uniform(1800, 3100) * u + 337 * u * u - 112 * np.sin(4 * u))
        )
        put(
            audio,
            at + 0.19 * j,
            0.068 * np.sin(np.pi * u) ** 2 * call,
            rng.uniform(0.13, 0.87),
        )
rustle = noise(600, 5800)
wood = noise(101, 417)
for at in [
    1.04,
    1.34,
    1.63,
    2.37,
    2.78,
    3.04,
    3.27,
    3.87,
    4.43,
    5.17,
    6.66,
    7.01,
    7.51,
    8.38,
    9.74,
    10.31,
    10.79,
    11.24,
    11.96,
    12.53,
    22.97,
    23.45,
    23.94,
    24.54,
    25.14,
    26.81,
    27.83,
    29.44,
    48.69,
]:
    i = int(at * sr)
    n = int(sr * rng.uniform(0.15, 0.54))
    u = t[:n]
    put(
        audio,
        at,
        (0.054 * wood[i : i + n] + 0.030 * rustle[i : i + n])
        * (1 - np.exp(-u * 85))
        * np.exp(-u * 9),
        rng.uniform(0.13, 0.87),
    )
for at, path in [(13.5, "forest.wav"), (18.0, "forest.wav"), (30.0, "field.wav")]:
    rate, s = read(path)
    assert rate == sr
    i = int(sr * at)
    audio[i : i + len(s)] += s / 32768 * 0.88
for at in np.arange(42.5, 52.8, 0.28):
    u = t[:7200]
    put(
        audio,
        at,
        0.009
        * np.sin(6.283 * 4600 * u)
        * np.sin(157 * u) ** 6
        * np.sin(np.pi * u / 0.15) ** 2,
        0.72,
    )
# Keep the original nature bed and duck it around the matched animal cue (Beat 12 at 44.0 s).
audio *= 10 ** (-8 * (ramp(43.88, 44.0) - ramp(45.72, 46.0))[:, None] / 20)
cue_path = Path("audio") / (profile["animal"] + ".wav")
if not cue_path.exists():
    cue_path = Path("../../assets/audio") / (profile["animal"] + ".wav")
cue_rate, clip = read(cue_path)
signal = clip.astype(float) / np.iinfo(clip.dtype).max
g = gcd(cue_rate, sr)
signal = resample_poly(signal, sr // g, cue_rate // g, axis=0)
at = int(44.0 * sr)
audio[at:at+len(signal)] += signal * .29
audio *= (ramp(0, 0.16) - ramp(52.47, 53.0))[:, None]
write("year.wav", sr, (np.tanh(audio * 1.26) * 31100).astype(np.int16))
