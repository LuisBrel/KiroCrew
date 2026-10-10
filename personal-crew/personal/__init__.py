"""Import alias: ``personal.protocol.*`` resolves to ``personal-protocol/protocol/*``.

The Protocol tests import ``personal.protocol...``. In the agents repository a
tracked ``personal -> personal-protocol`` symlink provided that name. This
package provides the same name without a symlink: its submodule search path is
the bundled ``personal-protocol/`` directory beside it. Run commands from this
app's root so the package is importable, for example
``python3 -B -m pytest personal-protocol/protocol/tests -q``.
"""

from pathlib import Path as _Path

__path__ = [str(_Path(__file__).resolve().parent.parent / "personal-protocol")]
