"""Original Realmfall skeleton. Build with Blender 4.3.2 (see the README).

Built with art/lib/bones.py: bare bones in rags, with a notched sword and eyes that glow.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.bones import skeleton

skeleton('src/assets/skeleton.glb', 'Skeleton', seed=101)
