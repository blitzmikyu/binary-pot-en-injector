#!/usr/bin/env python3
"""Generate and render pass-2 system-menu background jobs."""
import copy
import os
import os as _os
def __font_path__(name):
    here = _os.path.dirname(_os.path.abspath(__file__))
    for cand in (_os.path.join(here, 'fonts', name),
                 _os.path.join(here, '..', 'fonts', name),
                 _os.path.join('/usr/share/fonts/truetype/dejavu', name)):
        if _os.path.exists(cand):
            return cand
    raise SystemExit('required font not found: ' + name + ' — toolkit fonts directory missing?')

from typeset_pass2 import save_job, run_job_file

ROOT = os.path.dirname(os.path.abspath(__file__))


def r(box, text, size=22, align='left', text_box=None, **kw):
    d = {
        'box': box,
        'text': text,
        'size': size,
        'align': align,
        'stroke_w': 2,
        'shadow_offset': [2, 2],
        'clear_pad': 0,
    }
    if text_box is not None:
        d['text_box'] = text_box
    d.update(kw)
    return d


def systemdef_regions():
    # Coordinates are in the visible (left) 800x600 half.  Clear boxes tightly
    # surround original glyphs; wider text boxes give English room to breathe.
    return [
        r([330, 77, 470, 120], 'SYSTEM', 28, 'center', [320, 76, 480, 121], clear_pad=1),
        r([118, 135, 184, 162], 'Data', 21, 'left', [120, 135, 300, 162], margin=2),
        r([118, 176, 226, 202], 'Screen Mode', 20, 'left', [120, 176, 360, 202], margin=2),
        r([118, 216, 357, 242], 'Voice Cut on Click', 20, 'left', [120, 216, 430, 242], margin=2),
        r([118, 256, 308, 282], 'Skip Function', 20, 'left', [120, 256, 390, 282], margin=2),
        r([118, 296, 282, 322], 'BGM Volume', 20, 'left', [120, 296, 360, 322], margin=2),
        r([398, 296, 445, 322], 'Mute', 19, 'center', [382, 296, 460, 322]),
        r([636, 296, 687, 322], 'Max', 19, 'center', [620, 296, 704, 322]),
        r([118, 336, 282, 362], 'Voice Volume', 20, 'left', [120, 336, 370, 362], margin=2),
        r([398, 336, 445, 362], 'Mute', 19, 'center', [382, 336, 460, 362]),
        r([636, 336, 687, 362], 'Max', 19, 'center', [620, 336, 704, 362]),
        r([118, 376, 326, 402], 'Text Speed', 20, 'left', [120, 376, 360, 402], margin=2),
        r([398, 376, 445, 402], 'Slow', 19, 'center', [382, 376, 460, 402]),
        r([636, 376, 687, 402], 'Fastest', 19, 'center', [610, 376, 714, 402]),
    ]


def write_systemdef():
    for name in ('bg_systemdef', 'bg_systemdef_2'):
        spec = {
            'mode': 'dual_alpha',
            'source': f'gfx-orig/arc1/{name}.jpg',
            'output': f'gfx-work/arc1/{name}.jpg',
            'notes': 'System-menu labels; color half rebuilt and matching inverted-alpha silhouettes redrawn.',
            'regions': systemdef_regions(),
        }
        jp = os.path.join(ROOT, f'job-{name}.json')
        save_job(jp, spec)
        run_job_file(jp, ROOT)


def write_loadsave():
    for kind, title in (('load', 'LOAD'), ('save', 'SAVE')):
        for n in range(1, 11):
            name = f'bg_system{kind}{n:02d}'
            spec = {
                'mode': 'dual_alpha',
                'source': f'gfx-orig/arc1/{name}.jpg',
                'output': f'gfx-work/arc1/{name}.jpg',
                'notes': f'{title}-menu heading; page numbers and ruled rows are original English/numeric art.',
                'regions': [
                    r([340, 80, 464, 121], title, 25, 'center', [330, 80, 470, 121], clear_pad=1),
                ],
            }
            jp = os.path.join(ROOT, f'job-{name}.json')
            save_job(jp, spec)
            run_job_file(jp, ROOT)


def main():
    write_systemdef()
    write_loadsave()


if __name__ == '__main__':
    main()