"""Compatibility entry point. Historical round 20 generator archived in checkpoints/26."""
from pathlib import Path
import subprocess
if __name__=='__main__':
    subprocess.run(['bash','tools/review26.sh'],cwd=Path(__file__).resolve().parents[1],check=True)
