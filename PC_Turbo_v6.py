#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (C) 2026 Erick_cs. SPDX-License-Identifier: GPL-3.0-only
"""PC Turbo — ponto de entrada (é este arquivo que o atalho, o .bat e o PyInstaller usam).
O código fica na pasta pcturbo/; o mapa está em docs/ARQUITETURA.md e o que mudou em CHANGELOG.md."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pcturbo.main import *  # noqa: F401,F403  (scripts antigos usam PC_Turbo_v6.App, PC_Turbo_v6.parse_winget_upgrade...)
from pcturbo.main import run_app

if __name__ == "__main__":
    run_app()
