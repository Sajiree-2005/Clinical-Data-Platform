"""Vercel entry point: sample cohort only (uploads need a long-running server)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from clinical.demo import write_demo
from clinical.pipeline import Build
from clinical.server import make_handler

write_demo("/tmp/demo-data")
Build("/tmp/demo-data", "/tmp/out", key=os.urandom(32)).run()
handler = make_handler("/tmp/out")
