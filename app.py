"""Point d'entrée Hugging Face Spaces."""
import os
import runpy
import tempfile
from pathlib import Path

# Le disque du Space est en lecture seule hors /tmp : le journal des questions va dans /tmp.
os.environ.setdefault("JOURNAL_DIR", str(Path(tempfile.gettempdir()) / "journal"))
runpy.run_path(str(Path(__file__).resolve().parent / "plateforme" / "app.py"), run_name="__main__")
