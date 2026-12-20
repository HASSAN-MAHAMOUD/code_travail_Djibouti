"""Lanceur : `streamlit run interface.py` ouvre la plateforme (plateforme/app.py).
L'ancienne interface simple reste disponible dans app/interface_simple.py."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parent / "plateforme" / "app.py"), run_name="__main__")
