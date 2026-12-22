"""One known-bad row per check in build.py: python test_build.py (prints FAIL lines, exit = failures)."""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

R0 = {n: build.table(n) for n in build.NAMES}
fails = 0


def expect(code, what, change):
    global fails
    R = copy.deepcopy(R0)
    change(R)
    bad, _ = build.check(R)
    hit = [b for b in bad if b.startswith(code)]
    print(('ok   ' if hit else 'FAIL ') + code + ' ' + what)
    fails += not hit


def var(R, layer, option, name, value):
    for r in R['option_vars']:
        if (r['layer'], r['option'], r['var']) == (layer, option, name):
            r['value'] = value


bad0, _ = build.check(R0)
print(('ok   ' if not bad0 else 'FAIL ') + 'the shipped rows pass' + ('' if not bad0 else ': ' + bad0[0]))
fails += bool(bad0)
expect('H1', 'a loadout naming an option that does not exist', lambda R: R['presets'][2].update(color='nosuch'))
expect('H2', 'a layer with no "look" option', lambda R: R.update(options=[o for o in R['options'] if not (o['layer'] == 'frame' and o['id'] == 'look')]))
expect('H3', 'grey text on a grey page', lambda R: var(R, 'color', 'daylight', '--sub', '#b0b0b0'))
expect('H3', 'body text under 7:1', lambda R: var(R, 'color', 'daylight', '--ink', '#666666'))
expect('H3', 'a pale first chart colour on a light page', lambda R: var(R, 'color', 'daylight', 'cat', '#f0e442|#2a5bd7|#b23c0a|#0f7a54|#7a34e0|#8a5a12'))
expect('H3', 'chips whose page-coloured text sits on a pale accent', lambda R: var(R, 'color', 'daylight', '--acc', '#dddddd'))
expect('H4', 'a suggestion pointing nowhere', lambda R: R['suggests'][0].update(to='nosuch'))
expect('H5', 'a value that tries to close the rule', lambda R: var(R, 'shape', 'soft', '--r', '10px;} body{display:none'))
expect('H5', 'a value that loads a file', lambda R: var(R, 'shape', 'soft', '--r', 'url(http://x)'))
expect('H5', 'a property that is not a custom property', lambda R: R['option_vars'].append({'layer': 'shape', 'option': 'soft', 'var': 'display', 'value': 'none'}))
expect('H6', 'every loadout needing WebGL', lambda R: [o.update(gpu='webgl2') for o in R['options'] if o['layer'] == 'viz'])
expect('H7', 'a sound pack feel.js does not have', lambda R: var(R, 'sound', 'clicks', 'pack', 'nosuch'))
expect('H8', 'an option from an unknown take', lambda R: R['options'][3].update(take='nobody'))
expect('H9', 'a HUD term with a made-up state', lambda R: R['vocab'][0].update(state='maybe'))
print('%d failed' % fails)
sys.exit(fails)
