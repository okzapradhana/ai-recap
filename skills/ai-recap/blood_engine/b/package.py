from deck import starts, names, days, posters, caps
import recap as recap_data
from pathlib import Path
from base64 import b64encode
import subprocess as sp, json, sys


def probe(p):
    return json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "packet=pos,size,stream_index:stream=codec_name,duration,width,height,nb_frames",
                "-of",
                "json",
                p,
            ]
        )
    )


def b64(x):
    return b64encode(x).decode("ascii")


def store(p):
    key = Path(p).name
    with open(p, "rb") as src:
        while buf := src.read(786432):
            out.write(
                f'<script type="text/plain" data-asset="{key}">'
                + b64(buf)
                + "</script>\n"
            )


def check(p, n):
    info = probe(p)
    a, b = info["streams"]
    assert int(a["nb_frames"]) == n and a["width"] == 1080 and a["height"] == 1920
    assert a["codec_name"] == "h264" and b["codec_name"] == "aac"
    assert (
        abs(float(a["duration"]) - n / 30) < 1e-5
        and abs(float(b["duration"]) - n / 30) < 0.002
    ), (p, b["duration"])
    return [
        (int(q["pos"]), int(q["size"]))
        for q in info["packets"]
        if q["stream_index"] == 0
    ]


# Each beat's muxer headers and sound are stored once. Share video payload
# by slicing the same H.264 packets as the full film, without transcoding.
def pack(lang, out, meta):
    movie = f"recap-{lang}.mp4"
    frames = check(movie, starts[-1])
    original = Path(movie).read_bytes()

    def write_asset(p):
        key = Path(p).name
        with open(p, "rb") as src:
            while buf := src.read(786432):
                out.write(
                    f'<script type="text/plain" data-asset="{key}">'
                    + b64(buf)
                    + "</script>\n"
                )

    write_asset(movie)
    for k, (a, b) in enumerate(zip(starts, starts[1:])):
        base = f"{lang}-{k + 1:02}"
        target = f"exports/{base}.mp4"
        if "reuse" not in sys.argv:
            sp.run(
                f"ffmpeg -y -v error -ss {a / 30} -i {movie} -ss {a / 30} -i year.wav -map 0:v -map 1:a -t {(b - a) / 30} -c:v copy -c:a aac -b:a 192k -movflags +faststart {target}".split(),
                check=True,
            )
        packets = check(target, b - a)
        local = Path(target).read_bytes()
        recipe = []
        prev = 0
        for (pos, size), (off, length) in zip(packets, frames[a:b]):
            if prev < pos:
                recipe.append(b64(local[prev:pos]))
            if length == size and local[pos : pos + size] == original[off : off + size]:
                recipe.append([off, size])
            else:
                recipe.append(b64(local[pos : pos + size]))
            prev = pos + size
        if prev < len(local):
            recipe.append(b64(local[prev:]))
        meta["recipes"][base + ".mp4"] = recipe
        write_asset("exports/" + base + ".png")
        print("verified", base, b - a, flush=True)


target_langs = [arg for arg in sys.argv[1:] if arg in names] or list(names)
for lang in target_langs:
    meta = dict(
        starts=starts,
        names={lang: names[lang]},
        caps={lang: caps[lang]},
        days=days,
        calendar=recap_data.calendar["heatmap"],
        cost=recap_data.cost,
        peak=recap_data.peak["date"],
        recipes={},
    )
    with open(f"assets-{lang}.html", "w") as out:
        pack(lang, out, meta)
        out.write(
            "<script>const story=" + json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        )
