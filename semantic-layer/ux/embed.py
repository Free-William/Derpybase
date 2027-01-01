"""Build studio.html: app.html with every slot filled from studio_slots.csv, in row order.

What goes into the page is rows (studio_slots.csv: marker, kind, sources, why). Only the slots that compute
something are functions here, named by their row. pagekit/ fills each marker and stops the build if one
is missing or doubled. Run from this folder, after studio_bridge.py has written store.json (it runs this).
"""
import csv
import importlib.util
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, 'pagekit')
from pagekit import build, js, read, script, write  # noqa: E402
sys.path.insert(0, 'feel')
import feel_rows as feel  # noqa: E402  (feel/feel_rows.py: the feel tables and each look's CSS)


def csv_rows(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def depth(v):
    try:
        return int(v)
    except ValueError:
        return None


def flow_js(page):
    E = os.path.join('flow', 'energy')
    return (script('\n'.join(read(f) for f in (os.path.join('snap', 'kit.js'), os.path.join('flow', 'core.js'), os.path.join('flow', 'view.js'),
                                                os.path.join('flow', 'journeys.js'), os.path.join('flow', 'flow.js'), os.path.join('flow', 'layers.js'),
                                                os.path.join('flow', 'loops.js'))))
            + '\n// Layered flows: real US energy rows (flow/energy/build_energy.py from EIA MER Table 1.3)\nwindow.FLOW_ENERGY=' + read(os.path.join(E, 'energy_rows.json')).replace('</', '<\\/')
            + ';\n// US energy flow by sector (flow/energy/build_sectors.py from EIA MER Tables 2.2-2.6)\nwindow.FLOW_SECTORS=' + read(os.path.join(E, 'sectors_rows.json')).replace('</', '<\\/')
            + ';\n// Energy flow with loops: a wood-to-gas plant (PSI/EPFL published figures; flow/energy/wood_to_gas.json)\nwindow.FLOW_PLANT=' + read(os.path.join(E, 'wood_to_gas.json')).replace('</', '<\\/')
            + ';\n' + script(read(os.path.join('flow', 'layers_tab.js'))))


def adapt_js(page):
    """Build's workspace as rows, the parity floor's shallowest competitor depth per task, the canvas, and the dataset
    library's rows (lib.json, which modules/library/library.py build writes) with its tree and Studio workspace."""
    rows = {n: csv_rows(os.path.join('adapt', n + '.csv')) for n in ('places', 'tools', 'placements', 'workspaces', 'presentations', 'rules', 'peeks', 'xray', 'tabs', 'starts')}
    floor = {}
    for r in csv_rows(os.path.join('..', '..', 'testing', 'usability', 'parity_floor.csv')):
        d = [x for x in (depth(r['tableau_depth']), depth(r['powerbi_depth'])) if x is not None]
        if d:
            floor[r['id']] = min(d)
    LIB = os.path.join('..', '..', 'modules', 'library')
    library = 'window.LIB=' + read(os.path.join(LIB, 'lib.json')).replace('</', '<\\/') + ';\n' + read(os.path.join(LIB, 'tree.js')) + '\n' + read(os.path.join(LIB, 'studio.js'))
    # Homes and agents (modules/homes, from the communities' rows): the seven homes, their agents, who can speak for each
    # on which computer, and a probability tree of sealed forecasts, as one more card in "Start from a source".
    HV = os.path.join('..', '..', 'modules', 'homes')
    library += '\n;window.HOMES=' + read(os.path.join(HV, 'homes.json')).replace('</', '<\\/') + ';\n' + read(os.path.join(HV, 'studio.js'))
    return ('window.ADAPT_ROWS=' + js(rows, ensure_ascii=False) + ';window.ADAPT_FLOOR=' + json.dumps(floor) + ';\n'
            + script('\n'.join(read(os.path.join('adapt', f)) for f in ('adapt.js', 'canvas.js', 'source.js')) + '\n' + library))


def hyb_js(page):
    """The hybrids kit, each form (in order.json's order), the workbench and Studio's tab. The scene forms draw from the
    repo's own pipeline counts, clips and figures that hybrids/build.py gathers for the gallery, so a scene in Studio and
    in the gallery can never disagree."""
    H = 'hybrids'
    order = json.load(open(os.path.join(H, 'order.json')))
    entries = sorted((f for f in os.listdir(os.path.join(H, 'entries')) if f.endswith('.js')),
                     key=lambda f: (order.index(f[:-3]) if f[:-3] in order else len(order), f))
    spec = importlib.util.spec_from_file_location('hybrids_build', os.path.join(H, 'build.py'))
    hb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hb)
    data = ''.join('window.%s=%s;' % (k, js(v, separators=(',', ':'))) for k, v in (
        ('PIPE', hb.pipe_data()), ('HD', hb.hybrid_data()), ('TWO', hb.two_meanings()), ('EXPL', hb.explain_data()), ('WORLDS', hb.worlds_data()), ('PROC', hb.process_data()), ('HTUCK', csv_rows(os.path.join(H, 'tuck.csv'))), ('HTUCK_LOOKS', csv_rows(os.path.join(H, 'tuck_looks.csv')))))
    parts = [data, read(os.path.join(H, 'kit.js')), read(os.path.join(H, 'tuck.js'))] + [read(os.path.join(H, 'entries', f)) for f in entries] \
        + [read(os.path.join(H, f)) for f in ('plan.js', 'studio.js', 'studio_rows.js')] + [read(os.path.join('hybtab', 'tab.js'))]
    return '\n'.join('<script>' + script(t) + '</script>' for t in parts)


FEEL_ROWS = ('themes', 'looks', 'sound_packs', 'motion_sets', 'tricks', 'cues', 'surfaces', 'toy_pads', 'toy_patterns', 'toy_notes', 'work_styles')


def feel_css(page):
    """Each look's variables as one CSS block, then the skin: a second sheet made from Studio's own <style> sheets as
    they stand at this point (feel/skin.py), its colour rules under a look. looks.css adds shapes and textures."""
    from skin import skin
    look_css = feel.look_css(feel.tables(('looks',))['looks'])
    own = '\n'.join(re.findall(r'<style>(.*?)</style>', page, flags=re.S)).replace('/*FEELCSS*/', '')
    return (read(os.path.join('feel', 'feel.css')).replace('/*FEELLOOKS*/', look_css + '\n' + skin(own) + '\n' + read(os.path.join('feel', 'looks.css')))
            + '\n' + read(os.path.join('feel', 'toy.css')) + '\n' + '\n'.join(read(os.path.join('forms', f)) for f in forms_files('.css')))


def forms_files(ext):
    """Forms: the shapes the interface can take (forms/*.csv rows). forms.js/forms.css is the small core; every other
    .js and .css in forms/ is one family's forms, in name order."""
    return ['forms' + ext] + sorted(f for f in os.listdir('forms') if f.endswith(ext) and f != 'forms' + ext and not f.startswith(('test_', 'mutations')))


def feel_js(page):
    """The forms rows and the feel rows, then feel.js, toy.js, the forms, and styles.js last (a work style is a row
    that picks one form per family, so the forms load first)."""
    forms = {n: csv_rows(os.path.join('forms', n + '.csv')) for n in sorted(f[:-4] for f in os.listdir('forms') if f.endswith('.csv'))}
    return ('window.FORMS_ROWS=' + js(forms, ensure_ascii=False) + ';window.FEEL_ROWS=' + js(feel.tables(FEEL_ROWS), ensure_ascii=False) + ';\n'
            + script('\n'.join([read(os.path.join('feel', 'feel.js')), read(os.path.join('feel', 'toy.js'))]
                                + ['\n'.join(read(os.path.join('forms', f)) for f in forms_files('.js')), read(os.path.join('feel', 'styles.js'))])))


def byom_js(page):
    """Bring your own AI: the ask box can send your words to a model you choose (byom/providers.csv), under a reply
    contract (byom/contract.csv) and gates (byom/gates.csv). byom.js runs last and wraps runAgent. The relay (relay/*.csv,
    relay.js) comes first: it lets the provider row `relay` use a visitor's own AI chat by copy and paste."""
    rows = {n: csv_rows(os.path.join('byom', n + '.csv')) for n in ('providers', 'contract', 'gates', 'not_chat', 'browser_models', 'choice_aliases', 'title_claims')}
    relay = {n: csv_rows(os.path.join('relay', n + '.csv')) for n in ('sites', 'tasks', 'looks', 'steps', 'where', 'link_looks', 'messages')}
    _check_relay_rows(relay)
    return ('window.RELAY_ROWS=' + js(relay, ensure_ascii=False) + ';\n' + script(read(os.path.join('relay', 'relay.js')) + '\n' + read(os.path.join('relay', 'link.js'))) + '\n'
            + 'window.BYOM_ROWS=' + js(rows, ensure_ascii=False) + ';\n' + script(read(os.path.join('byom', 'byom.js'))))


def _check_relay_rows(relay):
    """Fail the build if relay/*.csv rows break URL, prefill, look, or message invariants."""
    errs, seen = [], set()
    for s in relay['sites']:
        sid = s.get('id', '').strip()
        if not sid or sid in seen:
            errs.append('relay/sites.csv: empty or duplicate id %r' % (sid,))
        seen.add(sid)
        ou, pu = (s.get('open_url') or '').strip(), (s.get('prefill_url') or '').strip()
        if ou and not ou.startswith('https://'):
            errs.append('relay/sites.csv: %s open_url must be https://' % sid)
        if pu and (not pu.startswith('https://') or '{q}' not in pu or int(s.get('prefill_max') or 0) <= 0):
            errs.append('relay/sites.csv: %s prefill_url must be https:// with {q} and positive prefill_max' % sid)
    if sum(1 for l in relay['looks'] if l.get('default') == 'yes') != 1:
        errs.append('relay/looks.csv: must have exactly one default=yes row')
    mids = {m.get('id', '').strip() for m in relay['messages']}
    for req in ('self_paste', 'truncated', 'empty_plan', 'too_big', 'clip_private', 'said_copy_fail', 'reopen_site'):
        if req not in mids:
            errs.append('relay/messages.csv: missing required message %s' % req)
    if errs:
        raise ValueError('\n'.join(errs))


def present_js(page):
    """Present and export: the modes, export targets, keys, slide regions, tones and Ctrl K actions are rows
    (present/*.csv); present.js reads them, draws slides with Studio's engine and writes the files."""
    rows = {n: csv_rows(os.path.join('present', n + '.csv')) for n in ('modes', 'exports', 'keys', 'slide', 'tones', 'actions', 'headlines', 'front')}
    return 'window.PRESENT_ROWS=' + js(rows, ensure_ascii=False) + ';\n' + script(read(os.path.join('present', 'present.js'))) + '\n' + script(read(os.path.join('present', 'front.js')))


def dock_js(page):
    """The dock and Watch this number. What a workbook save says, the cue it plays and how its time reads are rows
    (dock/save_words.csv, save_outcomes.csv, save_rules.csv); dock.js reads them, so a refused write is never "Saved"."""
    rows = {'words': csv_rows('dock/save_words.csv'), 'outcomes': csv_rows('dock/save_outcomes.csv'), 'rules': csv_rows('dock/save_rules.csv')}
    return 'window.DOCK_SAVE_ROWS=' + js(rows, ensure_ascii=False) + ';\n' + script(read(os.path.join('dock', 'dock.js')) + '\n' + read(os.path.join('dash', 'watch.js')))


def dash_move_js(page):
    """Arrange the dashboard: what a move is, the keys and the feel are rows (dash/moves.csv, move_keys.csv,
    move_tunings.csv); arrange.js reads them."""
    rows = {'moves': csv_rows('dash/moves.csv'), 'keys': csv_rows('dash/move_keys.csv'), 'tunings': csv_rows('dash/move_tunings.csv')}
    return 'window.DASH_MOVE_ROWS=' + js(rows, ensure_ascii=False) + ';\n' + script(read(os.path.join('dash', 'arrange.js')))


def known(page):
    return json.dumps(json.load(open('pipeline.json'))['known'] if os.path.exists('pipeline.json') else {}, sort_keys=True)


_journeys = []


def journeys_part(i):
    def part(page):
        if not _journeys:
            sys.path.insert(0, 'journeys')
            from build_journeys import bundle
            _journeys.extend(bundle())
        return _journeys[i]
    return part


FNS = {'flow_js': flow_js, 'adapt_js': adapt_js, 'hyb_js': hyb_js, 'feel_css': feel_css, 'feel_js': feel_js, 'byom_js': byom_js, 'present_js': present_js, 'dash_move_js': dash_move_js, 'dock_js': dock_js, 'known': known,
       'dotflow': journeys_part(0), 'triage': journeys_part(1), 'journeys': journeys_part(2)}

if __name__ == '__main__':
    page = build('app.html', 'studio_slots.csv', FNS, 'studio.html')  # before opening studio.html: the hybrids read the old one
    write('studio.html', page)  # pagekit.write forces newline='\n' so Windows builds match Linux/macOS
    # The Power BI / Tableau tab: compile the model just embedded and put the downloads and receipts in the page.
    subprocess.run([sys.executable, os.path.join('..', '..', 'kernel', 'bi_demo.py'), 'studio-payload', 'studio.html'], check=True)
    # Guarantee LF line endings survive post-processing on Windows (prevents CRLF breaking JS mutation anchors).
    with open('studio.html', 'rb') as f:
        raw = f.read()
    if b'\r\n' in raw:
        with open('studio.html', 'w', encoding='utf-8', newline='\n') as f:
            f.write(raw.decode('utf-8').replace('\r\n', '\n'))
