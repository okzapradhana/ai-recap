"""Composite report graphics over the bundled Blood footage."""
import argparse
from contextlib import ExitStack
from multiprocessing import Pool
from pathlib import Path
import subprocess

from PIL import Image

from deck import draw, names, posters, starts
import recap
from scene import ease

SIZE = (1080, 1920)
FRAME_BYTES = SIZE[0] * SIZE[1] * 3


def decoder(path):
    return subprocess.Popen([
        "ffmpeg", "-v", "error", "-threads", "2", "-i", str(path),
        "-threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ], stdout=subprocess.PIPE)


def encoder(language):
    keys = ",".join(str(index / 30) for index in starts[:-1])
    return subprocess.Popen([
        "ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-r", "30", "-s", "1080x1920", "-i", "-", "-i", "year.wav",
        "-c:v", "libx264", "-preset", "fast", "-threads", "3", "-bf", "0",
        "-force_key_frames", keys, "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"recap-{language}.mp4",
    ], stdin=subprocess.PIPE)


def compose(job):
    index, pixels, languages = job
    raw = Image.frombytes("RGB", SIZE, pixels)
    output = []
    for language in languages:
        frame = draw(raw.copy(), index, language)
        if index in posters:
            frame.save(f"exports/{language}-{posters.index(index) + 1:02}.png")
        output.append(frame.tobytes())
    return output


def jobs(shared, animal, languages):
    transition = starts[10]
    last_shared = None
    for index in range(starts[-1]):
        source = shared if index < transition else animal
        pixels = source.stdout.read(FRAME_BYTES)
        if len(pixels) != FRAME_BYTES:
            raise ValueError(f"Bundled Blood footage ended before frame {index}")
        if index == transition - 1:
            last_shared = Image.frombytes("RGB", SIZE, pixels)
        elif transition <= index < transition + 10:
            frame = Image.frombytes("RGB", SIZE, pixels)
            pixels = Image.blend(last_shared, frame, ease((index - transition + 1) / 11)).tobytes()
        yield index, pixels, languages


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path)
    parser.add_argument("languages", nargs="+", choices=tuple(names))
    args = parser.parse_args()
    Path("exports").mkdir(exist_ok=True)
    with Pool(4) as pool, ExitStack() as stack:
        shared = stack.enter_context(decoder(args.assets / "island.mp4"))
        animal_path = args.assets / (recap.profile["animal"] + ".mp4")
        animal = stack.enter_context(decoder(animal_path))
        outputs = [stack.enter_context(encoder(language)) for language in args.languages]
        frames = jobs(shared, animal, args.languages)
        try:
            for start in range(0, starts[-1], 8):
                batch = [next(frames) for _ in range(min(8, starts[-1] - start))]
                for pair in pool.imap(compose, batch):
                    for data, process in zip(pair, outputs):
                        process.stdin.write(data)
                if start % 240 == 0:
                    print(f"Compositing frame {start}/{starts[-1]}", flush=True)
        except BaseException:
            for process in [shared, animal, *outputs]:
                process.kill()
            raise
        for process in outputs:
            process.stdin.close()
        if any(process.wait() for process in [shared, animal, *outputs]):
            raise RuntimeError("FFmpeg could not read the Blood footage or encode the recap")


if __name__ == "__main__":
    main()
