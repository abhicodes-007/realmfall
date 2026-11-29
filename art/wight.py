"""Original Realmfall barrow wight. Build with Blender 4.3.2 (see the README).

Built with art/lib/bones.py: an armoured skeleton with a nasal helm, a breastplate,
pauldrons and a tattered cloak, a notched sword and eyes that glow.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.bones import skeleton

skeleton('src/assets/barrow-wight.glb', 'BarrowWight', armoured=True, seed=103)
