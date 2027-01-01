"""Moved: tools/research/pictures.py, for all sessions. This hands over to it."""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3, "research", "pictures.py"), run_name="__main__")
