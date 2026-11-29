"""Original Realmfall hill ogre: a pot belly, a small head on broad shoulders, and a spiked club.

Build with Blender 4.3.2 (see the README). Built with art/lib/brute.py: skin takes
the monster's colour, and the loincloth, fur and hair take its second colour.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.brute import Build, brute

brute(Build('HillOgre', hunch=.08, shoulders=.33, belly=1.35, arm=1.05, leg=.88, head=.85, hands=1.25, club=True, seed=89), 'src/assets/hill-ogre.glb')
