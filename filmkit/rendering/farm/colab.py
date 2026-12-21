"""The historical Python entry point delegates to the optional Colab CLI adapter."""

from modules.providers.colab import CHUNK, execute, run

__all__ = ("CHUNK", "execute", "run")
