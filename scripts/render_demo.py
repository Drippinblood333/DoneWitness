"""Pillow fallback for the append-only terminal output in record_demo.sh."""

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

COLORS = {
    "0": "#e6edf3",
    "1;36": "#79c0ff",
    "1;31": "#ff7b72",
    "1;32": "#7ee787",
    "33": "#e3b341",
}


def main() -> None:
    header, *events = map(json.loads, Path("demo.cast").read_text(encoding="utf-8").splitlines())
    font = ImageFont.truetype("DejaVuSansMono.ttf", 18)
    size = (header["width"] * 11, header["height"] * 22)
    frames = []
    delays = []
    text = ""
    for index, (time, kind, data) in enumerate(events):
        if kind != "o":
            continue
        text += data
        # A PTY read can split a line or an ANSI color sequence across events.
        screen = Image.new("RGB", size, "#0d1117")
        draw = ImageDraw.Draw(screen)
        x = y = 0
        color = COLORS["0"]
        for part in re.split(r"(\x1b\[[\d;]+m|\r?\n)", text):
            if part.startswith("\x1b["):
                color = COLORS[part[2:-1]]
            elif part.endswith("\n"):
                x, y = 0, y + 22
            else:
                draw.text((x, y), part, font=font, fill=color)
                x += len(part) * 11
        frames.append(screen)
        delay = min(4, events[index + 1][0] - time) if index + 1 < len(events) else 5
        delays.append(round(delay * 1000))

    frames[0].save("demo.gif", save_all=True, append_images=frames[1:], duration=delays, loop=0)


if __name__ == "__main__":
    main()
