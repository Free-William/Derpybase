"""Run with --meta DIR --out DIR and D set to a writable ledger directory."""
import sys

import blind_derpy
import build
import reality_plant


if __name__ == '__main__':
    if '--full' in sys.argv:
        raise SystemExit('Sample only')
    upstream = reality_plant.plant

    def plant(world, ids):
        cases = upstream(world, ids)
        blind_derpy.add(world, ids)
        return cases

    reality_plant.plant = plant
    raise SystemExit(build.main())
