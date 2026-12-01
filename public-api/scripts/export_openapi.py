"""Escribe public-api/openapi/openapi.json desde `render_spec()`.

Con `--check` no escribe: falla si el archivo quedó desactualizado (para el CI y antes de un commit).
"""

import argparse
import sys

from public_api.spec import SPEC_PATH, render_spec


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="solo verifica que el archivo esté al día")
    args = parser.parse_args()

    nueva = render_spec()
    actual = SPEC_PATH.read_text(encoding="utf-8") if SPEC_PATH.exists() else None
    if args.check:
        if actual != nueva:
            print(f"{SPEC_PATH.name} está desactualizada: corre `just public-api-openapi`", file=sys.stderr)
            return 1
        print(f"{SPEC_PATH.name} al día")
        return 0
    SPEC_PATH.parent.mkdir(exist_ok=True)
    SPEC_PATH.write_text(nueva, encoding="utf-8")
    print(f"{'Sin cambios' if actual == nueva else 'Actualizada'}: {SPEC_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
