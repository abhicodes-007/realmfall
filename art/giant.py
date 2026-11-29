"""Original Realmfall frost giant: tall and broad, with a great beard and a fur mantle.

Build with Blender 4.3.2 (see the README). Built with art/lib/brute.py: skin takes
the monster's colour, and the loincloth, fur and hair take its second colour.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.brute import Build, brute

brute(Build('FrostGiant', hunch=.04, shoulders=.34, belly=1.1, arm=1.05, leg=1.05, head=.95, hands=1.2, beard=True, fur=True, seed=97), 'src/assets/frost-giant.glb')
