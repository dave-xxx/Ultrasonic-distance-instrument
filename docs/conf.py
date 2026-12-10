"""Sphinx configuration for the Ultrasonic Distance Instrument documentation."""

import os
import sys

# Add repository root and drivers/ so Sphinx autodoc can import all modules
sys.path.insert(0, os.path.abspath(".."))
sys.path.insert(0, os.path.abspath("../drivers"))

# -- Project information -----------------------------------------------------

project = "Ultrasonic Distance Instrument"
author = "David Latzka, Dominik Pitrun, Vojtěch Smerekovský"
copyright = "2026, David Latzka, Dominik Pitrun, Vojtěch Smerekovský"
release = "1.0"

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

# Mock MicroPython-specific modules that are not available in standard Python
autodoc_mock_imports = [
    "machine",
    "utime",
    "framebuf",
]

# Include both the class docstring and __init__ docstring in class descriptions
autoclass_content = "both"
autodoc_member_order = "bysource"

# Napoleon settings (for Google-style docstrings in hcsr04.py and update_display.py)
napoleon_google_docstring = True
napoleon_numpy_docstring = False
napoleon_include_init_with_doc = False

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

# -- Options for HTML output -------------------------------------------------

html_theme = "alabaster"
html_theme_options = {
    "description": "MicroPython parking distance assistant for Raspberry Pi Pico W",
    "fixed_sidebar": True,
}
