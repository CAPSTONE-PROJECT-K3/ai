from importlib import import_module
from types import ModuleType

AVAILABLE = ("v1", "v2")
# Versi yang dipakai produksi. Naikkan hanya setelah versi baru lebih baik di dev dan test.
LATEST = "v2"


def get_prompt(version: str = LATEST) -> ModuleType:
    if version not in AVAILABLE:
        raise ValueError(f"Versi prompt tidak dikenal: {version}. Tersedia: {', '.join(AVAILABLE)}")
    return import_module(f"app.scoring.prompts.{version}")
