"""Original Realmfall ghoul. Build with Blender 4.3.2 (see the README).

Built with art/lib/brute.py: gaunt, hunched and long-armed, with pointed ears
and clawed hands. Skin takes the monster's colour, its rags the second colour.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.brute import Build, brute

brute(Build('Ghoul', hunch=.26, shoulders=.22, belly=.72, arm=1.2, leg=.95, head=.95, hands=.95, ears='pointed', brow=False, seed=107), 'src/assets/ghoul.glb')
