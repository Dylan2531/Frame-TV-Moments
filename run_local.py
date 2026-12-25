"""Linux container entry point. Run with python -I -S."""
import sys
import sysconfig
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import local_net

listener=local_net.start()
sys.path.append(sysconfig.get_path('purelib'))
import server
server.main(listener)
