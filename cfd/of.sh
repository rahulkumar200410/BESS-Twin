#!/bin/bash
export FOAM_INST_DIR=/usr/share/openfoam
source /usr/share/openfoam/etc/bashrc >/dev/null 2>&1 || true
export WM_PROJECT_DIR=/usr/share/openfoam
"$@"
