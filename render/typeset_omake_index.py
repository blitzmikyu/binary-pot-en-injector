#!/usr/bin/env python3
"""Binary Pot omake episode-index localization (v1.2.0 lane).

Unlike the pass-2 `typeset_titles.py` treatment -- which covered the whole
omake screen with a plaque panel and was swept out with the title-logo
exclusion -- this lane preserves the original artwork and Japanese logotype
untouched and replaces ONLY the five-row Japanese episode index with English
text rendered in the same cyan/white-outline style as the original.

The omake screen is reached from the title menu; its episode rows are the
user-facing navigation for the five bonus scenarios, so they must be English
for the section to count as translated.
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from typeset_pass2 import DEFAULT_FONT, save_job, font

ROOT = os.path.dirname(os.path.abspath(__file__))

EPISODES = [
    'Mission: Innerspace',
    'Raising a Daughter, Get You!',
    'Near-Future Overlord Chronicles',
    'Platonic but Lovey-Dovey in Uniform',
    'The Last Emperor',
]

# Index rows live in the lower-left quadrant.  Measured from the source:
# rows are at y ~= 442..466, 470..494, 500..524, 530..554, 558..582; the label
# column sits at x ~145-245 and the title column at x ~330-680.  We repaint
# the whole index band with a translucent dark-blue panel (matching the
# screen's palette) and then render the English rows on top.
BAND = (136, 426, 730, 594)   # x1,y1,x2,y2 covering all five rows incl. outlines
LABEL_X = 150
TITLE_X = 288
ROW_H = 28
Y0 = 447


def render(src_path, out_path):
    im = Image.open(src_path).convert('RGB')
    d = ImageDraw.Draw(im, 'RGBA')
    x1, y1, x2, y2 = BAND
    # Translucent navy panel, rounded, white-edged -- same family as the
    # typeset pass-2 UI panels but smaller and sitting where the original
    # text was, so no artwork beyond the text band is covered.
    d.rounded_rectangle(BAND, radius=12, fill=(16, 46, 102, 252),
                        outline=(255, 255, 255, 240), width=2)
    labf = font(DEFAULT_FONT, 17)
    tf = font(DEFAULT_FONT, 16)
    for i, ep in enumerate(EPISODES):
        y = Y0 + i * ROW_H
        d.text((LABEL_X, y), 'Bonus %d' % (i + 1), font=labf, fill='#ffffff',
               anchor='lm', stroke_width=2, stroke_fill='#13264c')
        d.text((TITLE_X, y), ep, font=tf, fill='#ffffff',
               anchor='lm', stroke_width=2, stroke_fill='#1a9bc8')
    im.save(out_path, quality=95)


def main():
    os.makedirs(os.path.join(ROOT, 'gfx-work', 'arc1'), exist_ok=True)
    for n in (1, 2):
        name = 'title_omake%d' % n
        src = os.path.join(ROOT, 'gfx-orig', 'arc1', name + '.jpg')
        out = os.path.join(ROOT, 'gfx-work', 'arc1', name + '.jpg')
        render(src, out)
        save_job(os.path.join(ROOT, 'job-%s.json' % name), {
            'mode': 'omake_episode_index_only',
            'source': 'gfx-orig/arc1/%s.jpg' % name,
            'output': 'gfx-work/arc1/%s.jpg' % name,
            'episodes': EPISODES,
            'band': list(BAND),
            'notes': ('v1.2.0 rework: original artwork and logotype preserved; '
                      'only the five-row Japanese episode index is replaced, '
                      'with English rows in the cyan-outline style. Supersedes '
                      'the pass-2 full-plaque treatment in excluded-title-logo/.'),
        })
        print('wrote', out)


if __name__ == '__main__':
    main()