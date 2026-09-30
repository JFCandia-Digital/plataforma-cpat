"""Credenciales AWS del proceso.

Cert no trae AWS_ACCESS_KEY_ID: boto usa el rol del pod y no se toca nada.
En el notebook, si el .env tiene llaves, esas mandan. Un AWS_PROFILE al lado
hace que boto ignore las llaves y busque un archivo que el contenedor no tiene.
"""

from __future__ import annotations

import os


def prefer_access_keys() -> None:
    if os.environ.get("AWS_PROFILE", None) == "":
        os.environ.pop("AWS_PROFILE", None)
    if not (os.getenv("AWS_ACCESS_KEY_ID") or "").strip():
        return
    os.environ.pop("AWS_PROFILE", None)
    os.environ.pop("AWS_SDK_LOAD_CONFIG", None)
