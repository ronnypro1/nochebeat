#!/usr/bin/env python3
"""Abre NocheBeat desde la carpeta del proyecto (y es la entrada del .exe de Windows)."""
import sys

if "--selftest" in sys.argv:
    # Prueba de un paquete. Va antes de importar la app para que, si algo falla al
    # cargar (por ejemplo libmpv), el motivo quede escrito en el archivo y no en un diálogo.
    from nochebeat.selftest import run

    position = sys.argv.index("--selftest") + 1
    sys.exit(run(sys.argv[position] if position < len(sys.argv) else None))

from nochebeat.app import main

main()
