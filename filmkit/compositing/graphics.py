"""Public motion design commands. Blender is not required."""

from modules.motion2d import audit, dependencies, doctor, render, signature

__all__ = ("audit", "dependencies", "doctor", "render", "signature")

if __name__ == "__main__":
    from modules.motion2d.__main__ import main

    main()
