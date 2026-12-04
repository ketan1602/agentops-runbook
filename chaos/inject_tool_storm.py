"""tool_storm: the bureau tool is called in a tight loop before the graph moves on."""

from __future__ import annotations

from chaos.base import Injector


class ToolStormInjector(Injector):
    mode = "tool_storm"
    injects = True
    REPEATS = 30

    def bureau_repeats(self, armed: bool) -> int:
        return self.REPEATS if armed else 1
