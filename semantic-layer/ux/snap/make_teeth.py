"""Writes the tooth rows (teeth_schemes.csv, teeth_marks.csv, teeth_grains.csv) into kit.js between the /*TEETH*/
markers, so every page that draws snap pieces reads the same rows. --check fails if kit.js is behind the rows."""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def rows(name):
    with open(os.path.join(HERE, name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def block():
    data = {'schemes': rows('teeth_schemes.csv'), 'marks': rows('teeth_marks.csv'), 'grains': rows('teeth_grains.csv')}
    return '/*TEETH*/' + json.dumps(data, separators=(',', ':'), ensure_ascii=False) + '/*/TEETH*/'


def main():
    p = os.path.join(HERE, 'kit.js')
    src = open(p, encoding='utf-8').read()
    new = re.sub(r'/\*TEETH\*/.*?/\*/TEETH\*/', lambda m: block(), src, flags=re.S)
    if '--check' in sys.argv:
        if new != src:
            sys.exit('kit.js is behind the tooth rows: run python snap/make_teeth.py')
        print('kit.js matches the tooth rows')
        return
    open(p, 'w', encoding='utf-8').write(new)
    print('wrote the tooth rows into kit.js')


if __name__ == '__main__':
    main()
