"""Compatibility entry point for the V1 review app.

Run the review interface with:

    streamlit run app.py

This file intentionally delegates to app.py so older launch commands still
open the current V1 page.
"""

from app import *  # noqa: F401,F403
