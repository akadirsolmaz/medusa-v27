import sys
import os
project_root = r"C:\Projects\MEDUSA"
src_path = os.path.join(project_root, "src")
if project_root not in sys.path:
    sys.path.insert(0, project_root)
if src_path not in sys.path:
    sys.path.insert(0, src_path)

try:
    from medusa.strategies.pairs_trading.signals import PairSignalGenerator
    print("âœ… PairSignalGenerator import edildi")
except Exception as e:
    print(f"âŒ HATA: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
