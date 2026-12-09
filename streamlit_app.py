"""Public demo entry point: always opens in presentation mode (no response logging, no LLM)."""
import os
import runpy
from pathlib import Path

os.environ['CH9_PRESENTATION_MODE'] = '1'
os.environ['CH9_ENABLE_LLM'] = '0'
os.environ['CH9_PUBLIC_DEMO'] = '1'
runpy.run_path(str(Path(__file__).with_name('app.py')), run_name='__main__')
