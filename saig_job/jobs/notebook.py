# ============================
# Config
# ============================

NOTEBOOK_SUFFIX = ".ipynb"
REQUIREMENTS_FILE = "requirements.txt"
SCRIPT_NAME = "saig-notebook"
RUN_SCRIPT = """\
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
export PYTHONUNBUFFERED=1
pip_install() { python3 -m pip install --user --quiet --no-warn-script-location "$@"; }
if [ -f requirements.txt ]; then echo "saig-job: installing requirements.txt"; pip_install -r requirements.txt; fi
python3 -c "import nbconvert, IPython" 2>/dev/null || { \
echo "saig-job: installing nbconvert and ipython"; pip_install nbconvert ipython; }
out="$(mktemp -d)"
python3 -m nbconvert --to script "$1" --output-dir "$out" --output notebook --log-level ERROR
script="$out/run.ipy"
mv "$(ls "$out"/notebook.* | head -n 1)" "$script"
cd "$(dirname "$1")"
echo "saig-job: running $1"
exec python3 -m IPython --no-banner "$script"
"""

# ============================
# Main logic
# ============================


def notebook_command(path: str) -> list[str]:
    return ["bash", "-c", RUN_SCRIPT, SCRIPT_NAME, path]
