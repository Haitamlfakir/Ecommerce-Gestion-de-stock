#!/usr/bin/env python3
"""Point d'entrée — Plateforme E-Commerce avec Gestion de Stock."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from gui.ecommerce_app import lancer_application


if __name__ == "__main__":
    lancer_application()
