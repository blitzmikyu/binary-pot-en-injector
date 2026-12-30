#!/usr/bin/env python3
"""Typeset the twenty sound-mode composer-comment cards.

All twenty source cards share one purple diagonal/checker background.  A low
percentile stack of the originals removes the sparse light text while keeping
that texture; English is then wrapped and fitted into the same two-tier layout.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')


from typeset_pass2 import (
    DEFAULT_FONT, save_job, font, fit_font, fit_wrapped, _draw_text_anchor
)

ROOT = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(ROOT, 'gfx-orig', 'arc1')
OUT = os.path.join(ROOT, 'gfx-work', 'arc1')

TRACKS = {
    1: ('First Avenue',
        "This song could never have come together without vocalist masa's overwhelming singing power. It's incredibly fast and incredibly high. How did it end up like this? It's warped, but I love it. Sorry for enjoying myself so much!"),
    2: ('Smile Reverse Thrust',
        "\"Reverse thrust\" has a nice ring to it, doesn't it? Apparently it was a buzzword in 1982. Incidentally, the other popular word that year was \"psychosomatic disorder.\" Are you okay?"),
    3: ("I'm Feeling at Peace",
        "The BGM for Binary Pot's office (backyard). Compared with the shop theme, \"Smile Reverse Thrust,\" I tried to make it feel more like an older sister (lol). Is this the right kind of comment?"),
    4: ('Spring (Couples Only)',
        'A warning motif asking whether even nature itself must bow before the supremacy of love... Sorry, never mind, I\'ll be quiet now (lol).'),
    5: ('Are You Ready!',
        "The BGM for H scenes. Let's make sure we're properly prepared, okay?"),
    6: ('Scatter, Snot',
        'This is the BGM for forced H. The other title candidate was "Cue the Thin Mosaic." ...I pray nobody understands what that means.'),
    7: ('Me Lounging, You Watching',
        "The BGM that plays in the protagonist's room. The easiest delivery in this game. Perhaps because it was finished early, this track alone felt out of place—yet it fit perfectly. Don't you think lazing around your own room is the ultimate luxury?"),
    8: ('Dance with the Rodents♪',
        'The theme of the World. I struggled hard to give it an amusement-park atmosphere. During production, I even had nightmares about the Mouse.'),
    9: ('Net s[e]rf',
        'The World battle theme. This was a persistent, desperate struggle to suppress my unconscious tendency to make everything sound earthy.'),
    10: ('Behind the Light',
        'I love blasting bass at explosive volume. I love playing inhuman fills on the drums. ...I held back a lot this time (lol).'),
    11: ('Right, Guys? ~Airheads Welcome~',
        'Everything I have to say is already contained in the title.'),
    12: ("We're the Plumber Brothers☆",
        "So that was the occupation of those brothers who eat mushrooms and grow huge. I only learned there was such a job title when the movie adaptation came out. I've been explaining nothing but titles for a while now, haven't I?"),
    13: ('Waitress Furinkazan',
        'Right, let me actually explain the song. This is a half-hearted arrangement of the OP "First Avenue" (end of explanation). Speaking of Furinkazan, there are the Takeda Four Heavenly Kings. I adore Masakage Yamagata and Masanobu Kosaka. Ahh.'),
    14: ('I Like Coppola',
        "BGM written for Miki and Carmine's battle(?) scene. This game's tracks, this one included, tend to have intros that stand out more than necessary, which caused me no end of grief. I owe the director more than I can say."),
    15: ("You're the Target.",
        'Material for tense scenes. At first I quickly wrote a loop only a few dozen seconds long, then forcibly stretched it out. I dug my own grave.'),
    16: ("Don't Cry, Okay?",
        "For quiet, sentimental scenes. It's simply a music box. Incidentally, I don't own a single music box. I want one. Music boxes are nice, aren't they?"),
    17: ('I Turned and There You Were',
        'Carefree BGM. ...Though it is kind of noisy for one. At first the melody overlapped the voices—a truly life-and-death trap. I owe the producer more than I can say.'),
    18: ('First Avenue (Long Ver.)',
        'It became symbolic of this game for me, too.'),
    19: ('Colors of Infinity',
        'This one came together surprisingly smoothly. Vocalist masa once again worked hard despite throat trouble (he did voice work too). Sorry the melody is difficult to sing. Please try it yourselves.'),
    20: ('Verdure',
        'The hardest delivery in this game. Since "Colors of Infinity" became serious, I agonized even more. Thank you for staying with me through all these silly comments. Happiness to you all.'),
}

TITLE_FILL = '#f7f5ff'
TITLE_STROKE = '#3f48ad'
BODY_FILL = '#f0edff'
BODY_STROKE = '#343a96'
SHADOW = '#17124d'


def make_template():
    stack = []
    for i in range(1, 21):
        im = np.array(Image.open(os.path.join(ORIG, f'sm_com{i:02d}.jpg')).convert('RGB'))
        stack.append(im)
    arr = np.stack(stack)
    # Text is light and sparse.  A low percentile removes it while retaining
    # both the upper diagonal grain and lower checkerboard.  A tiny brightness
    # correction compensates for compression noise inherent in low percentile.
    tmpl = np.percentile(arr, 5, axis=0).astype(np.uint8)
    return Image.fromarray(tmpl)


def render_one(num, template):
    title, body = TRACKS[num]
    im = template.copy()
    draw = ImageDraw.Draw(im)

    title_text = f'{num}. {title}'
    title_box = [5, 2, 440, 26]
    tf, tsz = fit_font(draw, title_text, title_box, 16, stroke_w=1,
                       font_path=DEFAULT_FONT, pad_x=2, pad_y=0, min_size=10)
    # shadow first, then pale fill with a subdued blue outline
    _draw_text_anchor(draw, (7, 13), title_text, tf, SHADOW, SHADOW, 1, 1, 'lm')
    _draw_text_anchor(draw, (6, 12), title_text, tf, TITLE_FILL, TITLE_STROKE, 1, 1, 'lm')

    body_box = [9, 29, 438, 97]
    bf, bsz, wrapped = fit_wrapped(draw, body, body_box, size=11, min_size=7,
                                   font_path=DEFAULT_FONT, spacing=1, stroke_w=0)
    # Manual multiline draw at upper-left.  The original comment uses the same
    # dense edge-to-edge paragraph treatment, so line spacing is deliberately tight.
    x, y = body_box[0], body_box[1] + 1
    draw.multiline_text((x + 1, y + 1), wrapped, font=bf, fill=SHADOW,
                        spacing=1, stroke_width=0)
    draw.multiline_text((x, y), wrapped, font=bf, fill=BODY_FILL,
                        spacing=1, stroke_width=0)
    return im, tsz, bsz, wrapped


def main():
    os.makedirs(OUT, exist_ok=True)
    template = make_template()
    template.save(os.path.join(ROOT, 'inspect', 'sm-com-clean-template.png'))
    for num in range(1, 21):
        name = f'sm_com{num:02d}'
        im, tsz, bsz, wrapped = render_one(num, template)
        out = os.path.join(OUT, f'{name}.jpg')
        im.save(out, quality=95)
        title, body = TRACKS[num]
        spec = {
            'mode': 'sm_comment_card',
            'source': f'gfx-orig/arc1/{name}.jpg',
            'output': f'gfx-work/arc1/{name}.jpg',
            'background': '5th-percentile clean median stack of sm_com01-20 (identical purple texture)',
            'title': {'text': f'{num}. {title}', 'box': [5, 2, 440, 26], 'size': tsz,
                      'fill': TITLE_FILL, 'stroke': TITLE_STROKE, 'stroke_w': 1},
            'comment': {'text': body, 'wrapped': wrapped, 'box': [9, 29, 438, 97],
                        'size': bsz, 'fill': BODY_FILL, 'spacing': 1},
            'notes': 'Composer comment translated; dense prose uses the original compact card layout.',
        }
        save_job(os.path.join(ROOT, f'job-{name}.json'), spec)
        print('wrote', out, 'sizes', tsz, bsz)


if __name__ == '__main__':
    main()