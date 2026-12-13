#!/usr/bin/env python3
"""Render C++ Day 1 lesson video: code editor, line-by-line reveal, Arabic captions."""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (35, 38, 41)          # Breeze dark
PANEL = (49, 50, 54)
EDITOR = (30, 31, 34)
TEAL = (0, 184, 169)
CORAL = (255, 107, 90)
TEXT = (239, 240, 241)
MUTED = (161, 169, 177)
# syntax colors
C_PRE = (198, 120, 221)    # preprocessor purple
C_KW = (86, 182, 194)      # keyword cyan
C_STR = (152, 195, 121)    # string green
C_NUM = (209, 154, 102)    # number orange
C_FN = (97, 175, 239)      # function blue
C_PLAIN = (220, 223, 228)
C_PUNCT = (171, 178, 191)

MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
AR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
AR_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
import os
if not os.path.exists(AR_B):
    AR_B = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"

f_code = ImageFont.truetype(MONO, 40)
f_code_b = ImageFont.truetype(MONO_B, 40)
f_tab = ImageFont.truetype(MONO, 34)
f_title = ImageFont.truetype(AR_B, 64)
f_sub = ImageFont.truetype(AR, 42)
f_cap = ImageFont.truetype(AR, 46)
f_cap_b = ImageFont.truetype(AR_B, 46)
f_term = ImageFont.truetype(MONO, 38)
f_foot = ImageFont.truetype(MONO, 34)

# code lines as (text, color) segments
CODE = [
    [("#include", C_PRE), (" <iostream>", C_STR)],
    [("using namespace", C_KW), (" std", C_PLAIN), (";", C_PUNCT)],
    [],
    [("int", C_KW), (" ", C_PLAIN), ("main", C_FN), ("() {", C_PUNCT)],
    [("    cout", C_PLAIN), (" << ", C_PUNCT), ('"Hello, C++!"', C_STR),
     (" << ", C_PUNCT), ("endl", C_PLAIN), (";", C_PUNCT)],
    [("    return", C_KW), (" ", C_PLAIN), ("0", C_NUM), (";", C_PUNCT)],
    [("}", C_PUNCT)],
]
LINE_TEXT = ["".join(s for s, _ in line) for line in CODE]

# stages: (caption_lines, typing_line_or_None, hold_seconds_after_typing, terminal_lines_shown)
STAGES = [
    (["أهلاً! اليوم نكتب أول برنامج لنا", "في C++: نطبع نصاً على الشاشة."], None, 3.2, 0),
    (["سطر التضمين: نستدعي مكتبة", "iostream المسؤولة عن الإدخال والإخراج."], 0, 3.4, 0),
    (["using namespace std تختصر علينا", "كتابة std:: قبل كل أمر."], 1, 3.2, 0),
    (["int main() هي نقطة بداية البرنامج،", "التنفيذ يبدأ من هنا دائماً."], 3, 3.2, 0),
    (["cout تطبع النص على الشاشة،", "و endl تنزل سطراً جديداً."], 4, 3.6, 0),
    (["return 0 تعني أن البرنامج", "انتهى بنجاح."], 5, 3.0, 0),
    (["القوس يغلق دالة main.", "البرنامج اكتمل!"], 6, 2.6, 0),
    (["نشغّل البرنامج…", "وذي النتيجة!"], None, 3.4, 3),
    (["جرّب بنفسك: غيّر النص واطبع اسمك.", "بكرة: المتغيرات!"], None, 3.6, 3),
]
TYPE_CPS = 16  # chars per second while typing

import re as _re
def ar_text(d, xy, text, font, fill, anchor="ra"):
    text = _re.sub(r"[A-Za-z][A-Za-z0-9_+.:()<>#]*", lambda m: "\u2066" + m.group(0) + "\u2069", text)
    d.text(xy, text, font=font, fill=fill, anchor=anchor, direction="rtl", language="ar")

def draw_frame(revealed, highlight, caption, term_lines, cursor_on):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # header
    d.rectangle([0, 0, W, 10], fill=TEAL)
    ar_text(d, (W - 60, 70), "تعلم C++ — اليوم 1", f_title, TEXT)
    ar_text(d, (W - 60, 165), "أول برنامج: طباعة نص بـ cout", f_sub, TEAL)
    # editor window
    ex0, ey0, ex1, ey1 = 50, 300, W - 50, 1050
    d.rounded_rectangle([ex0, ey0, ex1, ey1], 24, fill=EDITOR, outline=(70, 73, 78), width=2)
    # title bar
    d.rounded_rectangle([ex0, ey0, ex1, ey0 + 84], 24, fill=PANEL)
    d.rectangle([ex0, ey0 + 60, ex1, ey0 + 84], fill=PANEL)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = ex0 + 44 + i * 52
        d.ellipse([cx - 15, ey0 + 27, cx + 15, ey0 + 57], fill=c)
    # tab
    tx0 = ex0 + 220
    d.rounded_rectangle([tx0, ey0 + 16, tx0 + 300, ey0 + 84], 14, fill=EDITOR)
    d.text((tx0 + 36, ey0 + 30), "main.cpp", font=f_tab, fill=TEXT)
    d.ellipse([tx0 + 252, ey0 + 38, tx0 + 268, ey0 + 54], fill=CORAL)
    # code
    code_y = ey0 + 140
    line_h = 92
    gutter_x = ex0 + 96
    d.line([gutter_x, ey0 + 110, gutter_x, ey1 - 30], fill=(60, 63, 68), width=2)
    for i, segments in enumerate(CODE):
        y = code_y + i * line_h
        if highlight == i:
            d.rounded_rectangle([ex0 + 16, y - 12, ex1 - 16, y + 62], 12,
                                fill=(0, 90, 84))
        d.text((gutter_x - 24, y + 4), str(i + 1), font=f_tab, fill=MUTED, anchor="ra")
        n = revealed[i]
        x = gutter_x + 34
        for seg, color in segments:
            if n <= 0:
                break
            part = seg[:n]
            d.text((x, y), part, font=f_code, fill=color)
            x += d.textlength(part, font=f_code)
            n -= len(seg)
        if highlight == i and cursor_on:
            d.rectangle([x + 4, y + 4, x + 24, y + 50], fill=TEAL)
    # caption card
    cy0, cy1 = 1110, 1400
    d.rounded_rectangle([50, cy0, W - 50, cy1], 24, fill=PANEL)
    d.rectangle([W - 66, cy0 + 24, W - 50, cy1 - 24], fill=CORAL)
    for j, line in enumerate(caption):
        ar_text(d, (W - 110, cy0 + 58 + j * 92), line, f_cap, TEXT)
    # terminal
    ty0, ty1 = 1450, 1760
    d.rounded_rectangle([50, ty0, W - 50, ty1], 24, fill=(18, 19, 21),
                        outline=(70, 73, 78), width=2)
    d.text((90, ty0 + 26), "TERMINAL", font=f_tab, fill=MUTED)
    term = [("$ g++ main.cpp -o main", MUTED),
            ("$ ./main", MUTED),
            ("Hello, C++!", (152, 195, 121))]
    for j in range(term_lines):
        txt, col = term[j]
        d.text((90, ty0 + 96 + j * 68), txt, font=f_term, fill=col)
    # footer
    d.text((W // 2, 1830), "@talahqbq", font=f_foot, fill=MUTED, anchor="ma")
    return img

def main():
    out = sys.argv[1]
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "20", "-preset", "medium", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    revealed = [0] * len(CODE)
    total_frames = 0
    for caption, typing, hold, term in STAGES:
        if typing is not None:
            if typing == 3:
                revealed[2] = 0  # blank line stays blank
            full = len(LINE_TEXT[typing])
            dur = full / TYPE_CPS
            frames = max(1, int(dur * FPS))
            for f in range(frames):
                revealed[typing] = min(full, int((f + 1) / frames * full))
                img = draw_frame(revealed, typing, caption, term, (f // 15) % 2 == 0)
                ff.stdin.write(img.tobytes()); total_frames += 1
            revealed[typing] = full
        frames = int(hold * FPS)
        hl = typing
        for f in range(frames):
            img = draw_frame(revealed, hl, caption, term, (f // 15) % 2 == 0)
            ff.stdin.write(img.tobytes()); total_frames += 1
    ff.stdin.close()
    ff.wait()
    print(f"frames={total_frames} duration={total_frames/FPS:.1f}s rc={ff.returncode}")

if __name__ == "__main__":
    main()
