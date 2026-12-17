"""Maintainer-approved Freehand version and installed data location."""
from pathlib import Path

FREEHAND_VERSION = '0.1.5'
CODE_ROOT = Path(__file__).resolve().parent
# Releases contain software only; the profile and icon stay at the installation root.
DATA_ROOT = CODE_ROOT.parent.parent if CODE_ROOT.parent.name == 'releases' else CODE_ROOT
