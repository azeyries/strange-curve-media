import subprocess
import sys


def test_publish_runs_on_plain_python():
    """publish.yml installs no packages, so the publisher must import without them."""
    code = ("import sys\n"
            "for m in ('numpy', 'PIL', 'requests', 'soundfile'): sys.modules[m] = None\n"
            "import pipeline.publish.run")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
