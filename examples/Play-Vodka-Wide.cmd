@echo off
setlocal
cd /d "%~dp0"
set "LARP_MESH_INDIRECT_SPLIT=4"
set "LARP_MESH_WIDE=0"
set "LARP_MESH_HALF_CHUNKS=0"
if /i "%~1"=="eight" set "LARP_MESH_HALF_CHUNKS=1"
if /i "%~1"=="single" set "LARP_MESH_WIDE=2"
if /i "%~1"=="paired" set "LARP_MESH_WIDE=1"
set "LARP_AMBIENT_STABLE=1"
set "LARP_AMBIENT_TINTED_FILL=1"
set "LARP_UNDERWATER_GUARD=1"
set "LARP_NVIDIA_MATERIAL_FLICKER=1"
set "LARP_LOCAL_SHADOW_ISOLATION=1"
"vodka-launcher.exe"
if errorlevel 1 pause
