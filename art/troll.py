"""Original Realmfall frost troll: hunched and long-armed, with a heavy brow, tusks and a shaggy mane.

Build with Blender 4.3.2 (see the README). Built with art/lib/brute.py: skin takes
the monster's colour, and the loincloth, fur and hair take its second colour.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.brute import Build, brute

brute(Build('FrostTroll', hunch=.22, shoulders=.32, belly=1.0, arm=1.25, leg=.92, head=.9, hands=1.35, tusks=True, crest=True, ears='pointed', seed=83), 'src/assets/frost-troll.glb')
