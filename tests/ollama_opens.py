"""With Ollama installed but closed: does the setup find it, open it, and see it running?"""
import importlib
import subprocess
import sys
import time
import types
from pathlib import Path

import aqt

aqt.mw = types.SimpleNamespace()
package = types.ModuleType("addon")
package.__path__ = [str(Path(__file__).parents[1])]
sys.modules["addon"] = package
setup = importlib.import_module("addon.setup")
print("graphics card:", setup.graphics(), setup.other_cards())
command = setup.ollama_command()
print("command:", command)
assert command, "Ollama is installed, but the setup doesn't find it"
if setup.rephrase.detect()[0]:
    print("Ollama already runs")
else:
    subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
end = time.time() + 90
while not setup.rephrase.detect()[0]:
    assert time.time() < end, "Ollama didn't start"
    time.sleep(2)
print("OLLAMA OK", setup.rephrase.detect())
