from scene import font, ease
import numpy as np
import awards
import math
from math import sin, cos, pi, tau, exp
from PIL import Image, ImageDraw
from bisect import bisect_right
from pathlib import Path
import recap as R

bloom = np.loadtxt("bloom.dat")
icons = {
    name: Image.open("icons/" + file + ".png").convert("RGBA")
    for name, file in {
        "Claude Code": "claudecode-color", "Codex": "codex-color",
        "Antigravity": "antigravity-color", "Qwen": "qwen-color",
        "Gemini CLI": "geminicli-color", "Cursor": "cursor", "OpenCode": "opencode",
    }.items()
}
starts = [0, 90, 195, 300, 405, 540, 675, 795, 900, 1035, 1200, 1320, 1440, 1590]
posters = [57, 164, 258, 359, 511, 646, 736, 861, 974, 1169, 1306, 1344, 1570]
names = {
    "en": [
        "The seed",
        "Dating AI",
        "Deep roots",
        "Growth rings",
        "Top models",
        "Top harnesses",
        "Fruit harvest",
        "Words on repeat",
        "Prompt languages",
        "Rage prompts",
        "API estimate",
        R.animal,
        "Full bloom",
    ],
    "id": [
        "Benih",
        "Kencan AI",
        "Akar",
        "Cincin tahun",
        "Model teratas",
        "Harness teratas",
        "Panen",
        "Kata andalan",
        "Bahasa prompt",
        "Rage prompt",
        "Estimasi API",
        R.animal,
        "Mekar",
    ],
}
caps = {lang: R.captions(lang) for lang in names}
days = R.days


def wave(im, i, k, p):
    wave = Image.new("RGBA", (2160, 220))
    d = ImageDraw.Draw(wave)
    t = i / 30
    panic = ease((t - 33.7) / 1.3) - ease((t - 39.7) / 1.04)
    tension = ease((t - 14.5) / 19) - ease((t - 39.8) / 1.2)
    energy = (
        5
        + 7 * tension
        + 10 * panic
        + 12 * sum(exp(-(((t - z) / 0.105) ** 2)) for z in [34.66, 35.97, 37.91])
    )
    segs = len(starts) - 1
    step_x = 1980 / segs
    seg_w = int(step_x - 20)
    for j in range(segs):
        pts = []
        for x in range(seg_w):
            X = round(90 + step_x * j + x)
            a = (
                (X - 1080) * (0.016 + 0.008 * tension + 0.013 * panic)
                - t * 4
                - 2 * max(0, min(24, t - 16.5))
                - 9 * max(0, min(t - 34.3, 5.7))
            )
            y = 54 + energy * (
                sin(a) + panic * (0.29 * sin(3 * a + 0.7) + 0.15 * sin(5 * a))
            )
            pts.append((X, round(2 * y)))
        cut = seg_w - 1 if j < k else round((seg_w - 1) * p) if j == k else 0
        for path, col in [
            (pts[cut:], (255, 249, 241, 117)),
            (
                pts[: cut + 1],
                "#fff9ec" if j != k else "#ff875e" if k == 9 else "#ffda78",
            ),
        ]:
            if len(path) > 1:
                d.line(path, col, 11, joint="curve")
    wave = wave.resize((1080, 110), Image.Resampling.LANCZOS)
    im.paste(wave, (0, 0), wave)


white = "#fff6e9"
gold = "#ffd477"
mint = "#82e7cf"
rose = "#ff9aa6"
lilac = "#beafff"
dim = "#d7d0dd"


def draw(im, i, lang):
    k = bisect_right(starts, i) - 1
    first, last = starts[k : k + 2]
    n = i - first
    p = n / (last - first - 1)
    t = n / 30
    en = lang == "en"

    def L(a, b):
        return a if en else b

    def grow(start=0, end=0.72):
        return ease((t - start) / (end - start))

    def num(v):
        return R.local_number(v, lang)

    layer = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(layer)

    def tx(x, y, s, size, w=550, c=white, anchor="lm", limit=936):
        if isinstance(anchor, int):
            limit, anchor = anchor, "lm"
        size = int(size)
        while d.textlength(s, font=font(size, w)) > limit:
            size -= 1
        assert size >= 26, (s, size)
        box = d.textbbox((x, y), s, font=font(size, w), anchor=anchor)
        assert box[0] >= 8 and box[2] < 1075 and box[3] < 1919, (s, box)
        d.text((x, y), s, font=font(size, w), fill=c, anchor=anchor)

    def center(x, y, s, size, w=560, c=white, limit=935):
        tx(x, y, s, size, w, c, "mm", limit)

    def right(x, y, s, size, w=560, c=white, limit=935):
        tx(x, y, s, size, w, c, "rm", limit)

    def hair(y):
        d.line((72, y, 1008, y), "#52455e", 2)

    def row(y, a, b):
        tx(72, y, a, 40, 460, dim, limit=577)
        right(1008, y, b, 42, 625, white, limit=359)

    def title(a, b):
        tx(72, 1233, L(a, b), 70, 680)

    def number(s):
        tx(68, 1373, s, 119, 690, gold)

    def chip(x, y, r, c):
        d.ellipse((x - r, y - r, x + r, y + r), fill=c)

    def ink(x, y, s, size, c=white, w=700, limit=940):
        size = int(size)
        while size > 10 and font(size, w).getlength(s) > limit:
            size -= 1
        d.text(
            (x, y + 4),
            s,
            font=font(size, w),
            anchor="mm",
            fill=c,
            stroke_width=6,
            stroke_fill="#28182c",
        )

    def logo(name, x, y, r):
        side = max(1, int(r))
        if name in icons:
            mark = icons[name].resize((side, side), Image.Resampling.LANCZOS)
            layer.alpha_composite(mark, (round(x - side / 2), round(y - side / 2)))
        elif side >= 43:
            center(x, y, "".join(part[0] for part in name.split())[:2], max(26, side * .58), 750, "#281a30", 155)

    def arc(x, y, r, a, b, c, w):
        if b > a:
            d.arc((x - r, y - r, x + r, y + r), a, b, c, w)

    colors = R.palette
    tools = R.tools
    top_tool = tools[0]["display_name"] if tools else L("Unavailable", "Tidak tersedia")
    top_model = R.models[0]["model"] if R.models else L("Unavailable", "Tidak tersedia")
    def pct(value): return num(value) + "%"
    def duration(minutes):
        h, m = divmod(minutes, 60)
        return L(f"{h}h {m:02}m", f"{h}j {m:02}m")

    if k == 0:
        center(540, 1225, L("2026 AI Recap", "Recap AI 2026"), 88, 745, gold)
        center(540, 1314, L(f'{num(R.volume["total_sessions"])} sessions across {len(tools)} tools',
                                f'{num(R.volume["total_sessions"])} sesi di {len(tools)} tool'), 45)
        columns = max(1, (len(tools) + 1) // 2)
        for j, tool in enumerate(tools):
            r, col = divmod(j, columns)
            count = min(columns, len(tools) - r * columns)
            x = 540 + (col - (count - 1) / 2) * min(302, 940 / max(1, count))
            y = 1505 + r * 237
            u = bloom[max(0, n - 2 * j), 0]
            if u < .1:
                continue
            y += int(63 * (1 - u))
            c = colors[j % len(colors)]
            d.line((540, 1833, x, y), "#705547", 5)
            for m in range(8):
                a = m * pi / 4 + .13 * sin(t + j)
                chip(x + cos(a)*38*u, y + sin(a)*38*u, 24*u, c)
            chip(x, y, 48*u, white)
            logo(tool["display_name"], x, y, 68*u)
            if u > .7:
                center(x, y - 89, num(tool["sessions"]), 50, 720, c)
                center(x, y + 90, tool["display_name"], 37, 590, limit=224)
    elif k == 1:
        tx(68, 1216, L("How long you've been dating with AI?", "Sudah berapa lama kencan sama AI?"), 64, 725, white, limit=940)
        x, y = 304, 1528
        arc(x, y, 217, 0, 360, "#49384f", 14)
        for j in range(60):
            a = tau * j / 60
            d.line(
                [
                    (x + r * sin(a), y - r * cos(a))
                    for r in [187 if j % 5 else 168, 196]
                ],
                gold if j % 5 == 0 else dim,
                5 if j % 5 == 0 else 2,
            )
        a = tau * min(1, R.volume["longest_session_minutes"] / 720) * ease(n / 21)
        arc(x, y, 217, -90, -90 + math.degrees(a), gold, 14)
        d.line((x, y, x + 166 * sin(a), y - 166 * cos(a)), gold, 9)
        chip(x, y, 14, gold)
        center(x, 1470, duration(R.volume["longest_session_minutes"]), 65, 755)
        center(x, 1785, L("Longest session", "Sesi terlama"), 39, 560, gold)
        for j, (count, label) in enumerate(
            [
                (num(R.volume["total_sessions"]), L("main sessions", "sesi utama")),
                (num(R.volume["total_active_hours"]), L("active hours", "jam aktif")),
                (num(R.volume["total_prompts"]), L("human prompts", "prompt manusia")),
            ]
        ):
            Y = 1378 + j * 168
            tx(605, Y, count, 84, 730, colors[j])
            tx(609, Y + 69, label, 38)
    elif k == 2:
        tx(73, 1213, L("My longest streak", "Rekor beruntun"), 65, 710)
        tx(65, 1352, num(R.calendar["longest_streak_days"]) + L(" days", " hari"), 117, 750, gold)
        right(1007, 1360, num(R.calendar["active_days"]) + L(" active days", " hari aktif"), 43, 590, mint)
        for j, val in enumerate(days):
            x = 72 + ((j + 3) // 7) * 17.8
            y = 1490 + ((j + 3) % 7) * 24
            c = (
                ["#393246", "#23535b", "#287b73", "#3cb19b", "#7fe5bb"][R.calendar["heatmap"][j]["level"]]
                if n > 4
                else "#393246"
            )
            if R.calendar["heatmap"][j]["in_longest_streak"] and n > 8 + j % 7 * 2:
                c = gold
            d.rounded_rectangle((x, y, x + 14.8, y + 20), 3, c)
        for j, label in enumerate(
            L(["Jan", "Apr", "Jul", "Oct", "Dec"], ["Jan", "Apr", "Jul", "Okt", "Des"])
        ):
            tx([72, 301, 532, 765, 923][j], 1700, label, 34, 505, dim)
        center(
            540,
            1810,
            L("Most prompts at ", "Prompt terbanyak pukul ") + R.calendar["peak_hour_label"],
            46,
            630,
        )
    elif k == 3:
        center(540, 1202, L("My busiest day", "Hari tersibuk"), 70, 710)
        u = ease(n / 23)
        arc(540, 1518, 232, 0, 360, "#45384d", 24)
        arc(540, 1518, 232, -90, -90 + 360 * u * R.peak["active_hours"] / 24, gold, 24)
        for j in range(24):
            a = j * tau / 24
            chip(
                540 + 198 * sin(a),
                1518 - 198 * cos(a),
                5 if j % 3 else 8,
                gold if j < R.peak["active_hours"] else dim,
            )
        center(540, 1470, R.date_label(lang), 80, 720)
        center(540, 1566, num(R.peak["active_hours"]) + L(" hours", " jam"), 56, 650, gold)
        for j, (v, label) in enumerate(
            [(num(R.peak["sessions"]), L("sessions", "sesi")), (num(R.peak["prompts"]), L("prompts", "prompt"))]
        ):
            x = 165 + 750 * j
            y = 1385 + 261 * j
            d.line((x, y - 61, 540 + 35 * j, 1300 + 437 * j), colors[j], 4)
            chip(540 + 35 * j, 1300 + 437 * j, 13, colors[j])
            center(x, y, v, 78, 725, colors[j])
            center(x, y + 67, label, 37)
    elif k == 4:
        awards.pose(n)
        awards.labels(im, lang, kind="model")
        ink(540, 164, L("My top AI models", "Model AI teratasku"), 83)
        ink(
            540,
            254,
            L("Ranked by hours", "Urutan berdasarkan jam"),
            43,
        )
        tx(72, 1511, L("Hours by model", "Jam per model"), 48, 665)
        x = 72
        all_hours = sum(m["hours"] for m in R.models)
        slices = [{"label": m["model"], "hours": m["hours"], "sessions": m["sessions"]} for m in R.models[:3]]
        if len(R.models) > 3:
            slices += [{
                "label": L("Others", "Lainnya"),
                "hours": round(sum(m["hours"] for m in R.models[3:]), 1),
                "sessions": sum(m["sessions"] for m in R.models[3:]),
            }]
        for j, entry in enumerate(slices):
            h, label = entry["hours"], entry["label"]
            w = 936 * h / max(all_hours, .01)
            if w >= 2:
                d.rounded_rectangle((x, 1560, x + max(0, w - 5) * ease((n - 2 * j) / 14), 1605), 8, colors[j])
            x += w
            X, Y = 72 + 487 * (j % 2), 1671 + 111 * (j // 2)
            chip(X + 20, Y, 16, colors[j])
            tx(X + 54, Y - 21, label, 40, 660, colors[j], limit=400)
            tx(X + 54, Y + 24, num(h) + L("h", "j") + "   /   " + num(entry["sessions"])
               + L(" sessions", " sesi"), 34, 530, limit=400)
    elif k == 5:
        awards.pose(n)
        awards.labels(im, lang, kind="harness")
        ink(540, 164, L("My top harnesses", "Harness AI teratasku"), 83)
        ink(
            540,
            254,
            L("Ranked by hours", "Urutan berdasarkan jam"),
            43,
        )
        tx(72, 1511, L("Hours by harness", "Jam per harness"), 48, 665)
        x = 72
        all_hours = sum(tool["hours"] for tool in tools)
        slices = tools[:3]
        if len(tools) > 3:
            slices += [{"display_name": L("Others", "Lainnya"),
                       "hours": round(sum(tool["hours"] for tool in tools[3:]), 1),
                       "sessions": sum(tool["sessions"] for tool in tools[3:])}]
        for j, entry in enumerate(slices):
            h, label = entry["hours"], entry["display_name"]
            w = 936 * h / max(all_hours, .01)
            if w >= 2:
                d.rounded_rectangle((x, 1560, x + max(0, w-5)*ease((n-2*j)/14), 1605), 8, colors[j])
            x += w
            X, Y = 72 + 487 * (j % 2), 1671 + 111 * (j // 2)
            chip(X + 39, Y, 37, white)
            logo(label, X + 39, Y, 51)
            tx(X + 96, Y - 21, label, 40, 660, colors[j], limit=360)
            tx(X + 96, Y + 24, num(h) + L("h", "j") + "   /   " + num(entry["sessions"])
               + L(" sessions", " sesi"), 34, 530, limit=360)
    elif k == 6:
        tx(66, 1230, L("Busiest repos", "Repo tersibuk"), 76, 720)
        right(1008, 1240, L("Sessions", "Sesi"), 41, 580, gold)
        scale = max(4, math.ceil(max((row["sessions"] for row in R.repos), default=1) / 4) * 4)
        for j, x in enumerate(range(360, 961, 150)):
            d.line((x, 1320, x, 1724), "#50374b", 2)
            center(x, 1300, num(j * scale // 4), 30, 510, dim)
        for j, entry in enumerate(R.repos[:3]):
            repo, count, h, c = entry["repo"], entry["sessions"], entry["hours"], colors[j]
            y = 1399 + 129 * j
            u = ease((n - 3 * j) / 14)
            x = 360 + 600 * count * u / scale
            Y = y - 52 * (1 - u) + 12 * sin(pi * u)
            tx(69, y - 23, repo, 46, 670, c, 268)
            tx(70, y + 26, num(h) + L(" hours", " jam"), 36, 490, dim)
            d.line((360, y, x, Y), c, 9)
            chip(x, Y, 51, c)
            d.polygon(
                [(x - 3, Y - 47), (x + 21, Y - 72), (x + 48, Y - 71), (x + 28, Y - 50)],
                mint,
            )
            center(x, Y, num(count), 46, 810, "#21152c")
        pr_total = R.prs_mrs["total"] if isinstance(R.prs_mrs, dict) and R.prs_mrs.get("total") is not None else None
        if pr_total is not None:
            center(540, 1802, L(f"{num(pr_total)} verified PRs/MRs opened", f"{num(pr_total)} PR/MR terverifikasi dibuka"), 56, 700, gold)
        else:
            center(
                540,
                1802,
                L("PR and MR total unverified", "Total PR dan MR belum terverifikasi"),
                56,
                670,
                gold,
            )
    elif k == 7:
        from cue import flick

        flick(im, n)
        if n >= 12:
            tx(70, 1211, L("Words on repeat", "Kata yang selalu balik"), 66, 700)
        right(1004, 1217, L("Prompts", "Prompt"), 39, 520, dim)
        for j, entry in enumerate(R.words["top_words"][:5]):
            word, count = entry["word"], entry["count"]
            u = ease((n - 2 * j) / 9)
            x = 76 + j * 64
            y = [1339, 1451, 1540, 1621, 1696][j]
            c = [gold, mint, white, white, white][j]
            size = [140, 90, 74, 64, 58][j]
            if n >= j * 2 + 10:
                tx(x, y - 18 * (1 - ease((n - 10 - 2 * j) / 8)), word, size, 760, c, limit=740-x)
                d.line((min(790, x + font(size, 760).getlength(word) + 36), y, 801, y), "#685366", 2)
                right(1004, y, num(count), min(84, size), 680, c)
        phrases = R.words["top_phrases"]
        if phrases:
            text = L("Top phrase", "Frasa teratas") + f'    “{phrases[0]["phrase"]}”   ×{phrases[0]["count"]}'
            center(540, 1805, text, 48, 620, gold)
            d.line((358, 1846, 358 + 401 * ease((n - 12) / 12), 1846), gold, 5)
    elif k == 8:
        center(540, 1206, L("Prompt languages", "Bahasa prompt"), 64, 700)
        sh = R.language["human_shares"]
        for j, (cx, col, pv, lbl, cnt) in enumerate([
            (288, gold, pct(sh["en_pct"]), L("English", "Inggris"), num(sh["en_count"])),
            (792, mint, pct(sh["id_pct"]), L("Indonesian", "Indonesia"), num(sh["id_count"])),
        ]):
            u = ease((n - 2 * j) / 14)
            dy = int(18 * (1 - u))
            center(cx, 1300 + dy, pv, 82, 740, col, 360)
            lbl_w = d.textlength(lbl, font=font(34, 580))
            chip(cx + 12 - lbl_w / 2 - 18, 1370 + dy, 9, col)
            center(cx + 12, 1370 + dy, lbl, 34, 580, white, 320)
            center(cx, 1408 + dy, cnt + L(" prompts", " prompt"), 27, 480, dim, 300)

        bar_x0, bar_w, bar_y, bar_h = 72, 936, 1448, 22
        d.rounded_rectangle((bar_x0, bar_y, bar_x0 + bar_w, bar_y + bar_h), 11, "#2f273d")
        fill_u = ease(n / 18)
        if fill_u > 0.01:
            id_w = max(18 * fill_u if sh["id_count"] > 0 else 0, bar_w * (sh["id_pct"] / 100.0) * fill_u)
            en_w = max(0, bar_w * fill_u - id_w)
            if en_w >= 4:
                d.rounded_rectangle((bar_x0, bar_y, bar_x0 + en_w - 4, bar_y + bar_h), 10, gold)
            if id_w >= 4:
                d.rounded_rectangle((bar_x0 + en_w, bar_y, bar_x0 + en_w + id_w, bar_y + bar_h), 10, mint)

        tx(72, 1516, L("Across top models", "Di model teratas"), 36, 620, white, 620)
        right(1008, 1516, L("Prompts", "Prompt"), 31, 520, dim, 220)
        model_rows = R.language.get("by_model", [])[:5]
        max_tot = max((r["total"] for r in model_rows), default=1)
        track_x0, track_w = 358, 540
        for j, row_m in enumerate(model_rows):
            ry = 1578 + j * 60
            u = ease((n - 4 - 2 * j) / 16)
            tx(72, ry, row_m["model"], 32, 580, white, 272)
            d.rounded_rectangle((track_x0, ry - 11, track_x0 + track_w, ry + 11), 10, "#2a2338")
            tot_w = max(24.0, track_w * (row_m["total"] / max_tot)) * u
            if tot_w >= 6:
                f_id = row_m["id"] / max(1, row_m["total"])
                w_id = max(14.0 * u if row_m["id"] > 0 else 0.0, tot_w * f_id)
                w_en = max(0.0, tot_w - w_id)
                if w_en >= 4:
                    d.rounded_rectangle((track_x0, ry - 11, track_x0 + max(6, w_en - (3 if w_id >= 4 else 0)), ry + 11), 10, gold)
                if w_id >= 4:
                    d.rounded_rectangle((track_x0 + w_en, ry - 11, track_x0 + w_en + w_id, ry + 11), 10, mint)
                if row_m["id_pct"] >= 1.0 and u > 0.85:
                    tx(track_x0 + tot_w + 14, ry, f'{num(row_m["id_pct"])}% ID', 26, 620, mint, 150)
            right(1008, ry, num(row_m["total"]), 33, 660, gold if j == 0 else white, 95)
    elif k == 9:
        tx(72, 1196, L("Rage Prompts Count", "Jumlah Rage Prompt"), 64, 710)
        tx(66, 1320, num(R.frustration["rage_prompt_count"]), 122, 750, "#ff8969")
        tx(
            364,
            1292,
            L("rage prompts", "rage prompt"),
            48,
            620,
            white,
            640,
        )
        tx(
            364,
            1354,
            pct(R.frustration["rage_share_pct"])
            + L(" of all prompts · streak ", " dari semua prompt · rekor ")
            + num(R.frustration["longest_rage_streak"]),
            35,
            510,
            dim,
            640,
        )
        wordings = R.frustration.get("wording_triggers") or []
        stats = [(w["wording"], w["count"]) for w in wordings[:3]]
        if not stats:
            stats = [("fix it", 0)]
        pts = []
        positions = [212, 540, 868]
        for x in range(70, 1011, 2):
            y = 1480 + 5 * sin(x * .1 + t * 6)
            for j, (_, count) in enumerate(stats):
                a = (x - positions[j]) / 18
                y -= ease((n - j * 20) / 7) * (34 + 46 * count / max(stats[0][1], 1)) * cos(a * 1.7) * exp(-a * a * .54)
            pts.append((x, y))
        d.line(pts, "#ff866a", 6)
        for j, (wording, count) in enumerate(stats):
            if n >= j * 20:
                center(positions[j], 1554, f"“{wording}”", 38, 670, gold if j == 0 else white, limit=305)
                center(positions[j], 1608, "×" + num(count), 42, 700, rose)
        quote = R.frustration.get("example_quote")
        if quote:
            d.rounded_rectangle((72, 1672, 1008, 1858), 20, "#231c36", outline="#ff866a66", width=2)
            d.rounded_rectangle((72, 1672, 84, 1858), 6, "#ff866a")
            tx(112, 1708, L("You ever said...", "Kamu pernah bilang..."), 28, 640, rose, 480)
            words_q = f"“{quote}”".split()
            lines_q, cur = [], ""
            q_font = font(34, 540)
            for w_tok in words_q:
                cand = (cur + " " + w_tok).strip()
                if d.textlength(cand, font=q_font) <= 860:
                    cur = cand
                else:
                    if cur:
                        lines_q.append(cur)
                    cur = w_tok
            if cur:
                lines_q.append(cur)
            if len(lines_q) > 2:
                lines_q = lines_q[:2]
                while d.textlength(lines_q[1] + "…”", font=q_font) > 860 and " " in lines_q[1]:
                    lines_q[1] = lines_q[1].rsplit(" ", 1)[0]
                lines_q[1] = lines_q[1].rstrip(".,;:") + "…”"
            for li, line_txt in enumerate(lines_q):
                tx(112, 1762 + li * 48, line_txt, 34, 540, white, 868)
    elif k == 10:
        center(540, 1216, L("Estimated cost at API rates", "Estimasi biaya dengan tarif API"), 61, 695)
        x, y = 303, 1524
        arc(x, y, 205, 0, 360, "#45384d", 31)
        a = -90
        rows = R.cost_rows(R.cost["by_model"], n=4)
        total = sum(row["usd"] for row in rows)
        for j, entry in enumerate(rows):
            b = a + 360 * entry["usd"] / max(.01, total)
            arc(x, y, 205, a + 1, a + 1 + max(0,b-a-2)*ease((n-2*j)/16), colors[j], 31)
            a = b
            Y = 1384 + 79*j
            tx(548, Y, entry["name"] or L("Others", "Lainnya"), 35, 575, colors[j], 275)
            right(1008, Y, ("$" if en else "US$") + num(round(entry["usd"])), 37, 650, limit=175)
        center(x, y - 17, R.cost_label(lang), 70, 750, white, 318)
        center(x, y + 56, "USD", 36, 540, gold)
        compact = [R.short_tokens(R.cost[key], lang) for key in ("input", "output", "cache_write", "cache_read")]
        center(540, 1796, f"{compact[0]} input   /   {compact[1]} output", 39, 555)
        center(540, 1848, L(f"{compact[2]} cache write   /   {compact[3]} cache read",
                             f"{compact[2]} cache tulis   /   {compact[3]} cache baca"), 34, 520, dim)
    elif k == 11:
        center(540, 1164, L("Your AI animal", "Hewan AI kamu"), 42, 550, mint)
        center(540, 1248, R.animal, 75, 725)
        x, y = 540, 1575

        def radar(rs):
            return [
                (x + 207 * sin(a * pi / 2) * r, y - 158 * cos(a * pi / 2) * r)
                for a, r in enumerate(rs)
            ]

        for r in [0.33, 0.66, 1]:
            pts = radar([r] * 4)
            d.line(pts + pts[:1], "#756588", 3)
        pts = radar(
            [r * ease((n - j * 2) / 18) for j, r in enumerate([R.profile["axes"][key]/100 for key in ("model_tier", "thinking_effort", "planning_habit", "subagent_scale")])]
        )
        d.polygon(pts, "#225263")
        d.line(pts + pts[:1], mint, 5)
        counts = R.profile["raw_counts"]
        for j, (X, Y, label, value) in enumerate(
            [
                (540, 1370, L("Flagship turns", "Giliran flagship"), num(counts["flagship_turns"]) + " / " + num(counts["total_model_turns"])),
                (904, 1554, L("High-effort turns", "Giliran intens"), num(counts["high_thinking_turns"]) + " / " + num(counts["total_assistant_turns"])),
                (540, 1793, L("Planned sessions", "Sesi terencana"), num(counts["planning_sessions"]) + " / " + num(counts["main_sessions"])),
                (172, 1574, L("Sub-agents", "Subagen"), num(counts["subagent_spawns"])),
            ]
        ):
            px, py = pts[j]
            d.polygon(
                [(px - 15, py - 10), (px, py - 19), (px + 15, py - 10), (px, py)], white
            )
            d.polygon(
                [
                    (px - 15, py - 10),
                    (px, py),
                    (px + 15, py - 10),
                    (px + 15, py + 9),
                    (px, py + 18),
                    (px - 15, py + 9),
                ],
                colors[j],
            )
            center(X, Y - 28, value, 51, 720, colors[j], 280 if j % 2 else 585)
            center(X, Y + 30, label, 36, 540, white, 280 if j % 2 else 580)
    else:
        chip(141, 1215, 72, gold)
        chip(141, 1215, 64, "#2b213b")
        if R.profile["animal"] == "honey_badger":
            # Crisp front-facing storybook Honey Badger emblem matching the 3D hero
            for sx in (-1, 1):
                chip(141 + sx * 34, 1185, 13, "#e6ecf2")
                chip(141 + sx * 34, 1186, 7, "#242130")
            d.ellipse((100, 1179, 182, 1255), fill="#242130")
            d.pieslice((100, 1173, 182, 1236), 192, 348, fill="#e6ecf2")
            d.ellipse((116, 1213, 166, 1253), fill="#3d394e")
            for sx in (-1, 1):
                chip(141 + sx * 19, 1214, 9, "#fff9dc")
                chip(141 + sx * 19, 1214, 5, "#161221")
                chip(141 + sx * 17, 1211, 2, "#ffffff")
                d.line((141 + sx * 11, 1204, 141 + sx * 27, 1200), "#161221", 4)
            d.ellipse((133, 1226, 149, 1238), fill="#161221")
        else:
            for side in (-1, 1):
                d.line((141+side*13, 1206, 141+side*30, 1173), white, 4)
                chip(141+side*30, 1173, 6, mint)
            chip(141, 1225, 39, "#ee6944")
        tx(243, 1179, L("My 2026 AI Recap", "Recap AI 2026-ku"), 37, 510, mint)
        tx(
            240,
            1250,
            R.animal,
            59,
            660,
            white,
            765,
        )
        pr_total = R.prs_mrs["total"] if isinstance(R.prs_mrs, dict) and R.prs_mrs.get("total") is not None else None
        pr_card = (L(f"{num(pr_total)} PRs/MRs", f"{num(pr_total)} PR/MR") if pr_total is not None else L("Unverified", "Belum terverifikasi"))
        for j, (a, b) in enumerate(
            [
                (L("Top tool", "Tool utama"), top_tool),
                (L("Top model", "Model utama"), top_model),
                (L("PRs & MRs opened", "PR & MR dibuka"), pr_card),
                (L("Longest streak", "Rekor beruntun"), num(R.calendar["longest_streak_days"]) + L(" days", " hari")),
                (
                    L("API estimate (USD)", "Estimasi API (USD)"),
                    R.cost_label(lang),
                ),
                (L("Flagged prompts", "Prompt terindikasi"), pct(R.frustration["rage_share_pct"])),
            ]
        ):
            x = 81 + j % 2 * 482
            y = 1433 + j // 2 * 157
            if n >= j * 2:
                h = ease((n - j * 2) / 8)
                y += 42 * (1 - h)
                if not h:
                    continue
                c = colors[j % 5]
                if j < 2:
                    logo(top_tool, x + 22, y, 39) if j == 0 else d.polygon(
                        [
                            (x, y - 16),
                            (x + 15, y),
                            (x + 22, y - 19),
                            (x + 32, y),
                            (x + 43, y - 16),
                            (x + 39, y + 13),
                            (x + 4, y + 13),
                        ],
                        gold,
                    )
                elif j == 2:
                    chip(x + 21, y, 16, rose)
                elif j == 3:
                    for m in range(4):
                        chip(x + 12 + 18 * (m % 2), y - 9 + 18 * (m // 2), 7, gold)
                elif j == 4:
                    arc(x + 21, y, 19, -90, 230, mint, 7)
                else:
                    d.line(
                        (x, y, x + 12, y, x + 22, y - 17, x + 31, y + 14, x + 40, y),
                        rose,
                        5,
                    )
            tx(x + 55, y, a, 35, 510, dim, 391)
            tx(x, y + 63, b, 51, 660, gold if j >= 2 else white, 435)
    alpha = 1 if k >= 10 else min(grow(0, .23) if k else 1, ease((last-i)/6))
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    im.paste(layer, (0, 0), layer)
    if i < 540:
        from transition import passby
        passby(im, i)
    elif 540 <= i < 675:
        from transition import passby
        passby(im, i - 135)
    elif i < 1200:
        from transition import passby
        passby(im, i - 135)
    wave(im, i, k, p)
    return im


def base(i):
    if i < 540:
        src_idx = i
    elif i < 675:
        # Replicate exact 3D podium animation frames (0405..0539) for Beat 06 Top Harnesses
        src_idx = i - 135
    elif i < 1200:
        src_idx = i - 135
    else:
        src_idx = None

    if src_idx is not None:
        bed = Path("cache") / f"{src_idx:04d}.jpg"
        if not bed.exists():
            bed = Path("../../island-B/cache") / bed.name
        with Image.open(bed) as still:
            return still.convert("RGB")

    location = Path("../sapa/frames") / f"0-{i - 1200:03d}.jpg"
    with Image.open(location) as still:
        im = still.convert("RGB")
    if 1200 <= i < 1210:
        im = Image.blend(base(1199), im, ease((i - 1199) / 11))
    return im


if __name__ == "__main__":
    cols = 4
    rows_n = math.ceil(len(posters) / cols)
    for lang in names:
        sheet = Image.new("RGB", (330 * cols, 587 * rows_n), "#121020")
        for k, i in enumerate(posters):
            im = draw(base(i), i, lang)
            im.save(f"exports/{lang}-{k + 1:02}.png")
            sheet.paste(im.resize((330, 587)), (330 * (k % cols), 587 * (k // cols)))
        sheet.save(f"{lang}.jpg", quality=95)
