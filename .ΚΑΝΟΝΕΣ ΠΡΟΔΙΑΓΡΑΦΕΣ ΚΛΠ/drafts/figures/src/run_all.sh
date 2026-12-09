set -e
cd "$(dirname "$0")"
venv/Scripts/python.exe build_docx.py
venv/Scripts/python.exe format_docx.py
D=$(ls -d "C:/Users/nmakarounis/Desktop/UniLab/thesis/".*ΚΛΠ/drafts)
cp "$D/Unilabs fix 3.docx" work/fix3.docx
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -w "$PWD/word_update.ps1")" -Path "$(cygpath -w "$PWD/work/fix3.docx")" -Pdf "$(cygpath -w "$PWD/work/fix3.pdf")" 2>&1 | tail -3
