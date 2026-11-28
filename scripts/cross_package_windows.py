#!/usr/bin/env python3
"""Run the framework's release packager for --platform windows on a Linux host.

The framework only supports cutting the Windows package on a Windows host
(package_title_release.py: "Windows packages are built on a Windows host").
This driver changes exactly one thing: it answers "windows" to that host check.
Everything else (build flags, staging, payload gates, import-table check,
manifest, ZIP, re-verification) is the unmodified framework code. The
"toolchain bin" directory it is given holds Linux wrapper scripts named
cmake.exe / ninja.exe / gcc.exe / g++.exe / objdump.exe that call the MinGW-w64
cross tools (scripts/package_windows.sh writes them).

Called by scripts/package_windows.sh; needs PSXRECOMP_FRAMEWORK in the
environment.
"""
import os
import sys

fw = os.environ.get('PSXRECOMP_FRAMEWORK')
if not fw or not os.path.isfile(os.path.join(fw, 'tools', 'package_title_release.py')):
    sys.exit('cross_package_windows.py: PSXRECOMP_FRAMEWORK must point at the psxrecomp checkout')
sys.path.insert(0, os.path.join(fw, 'tools'))
import package_title_release as p  # noqa: E402

p.host_platform = lambda: 'windows'
sys.exit(p.main(sys.argv[1:]))
