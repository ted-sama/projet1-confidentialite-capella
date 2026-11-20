#!/usr/bin/env bash
# Démo du démonstrateur v1 (jalon J2), à lancer depuis n'importe où : bash code/demo.sh
set -u
cd "$(dirname "$0")"
F=../fichiers_test

pause() { echo; read -r -p "  [Entrée pour continuer]" _; echo; }

echo "=== 1. Campagne de tests : 14 scénarios ==="
python3 run_tests.py
pause

echo "=== 2. Cas nominal : la nouvelle itération ajoute une fonction (M1') ==="
python3 capella_diff.py "$F/custom/SmokeDetector_M1_secu.capella" "$F/SmokeDetector_M1'.capella"
pause

echo "=== 3. Incohérence : la FunctionalChain 2 visée par un incident a disparu (M1'') ==="
python3 capella_diff.py "$F/custom/SmokeDetector_M1_secu.capella" "$F/SmokeDetector_M1''.capella" \
  | grep -v "^  - "
pause

echo "=== 4. Fuite : un fichier de niveau n contient des annotations secu: ==="
python3 capella_diff.py "$F/SmokeDetector_M1.capella" "$F/custom/SmokeDetector_M1_fuite.capella"
