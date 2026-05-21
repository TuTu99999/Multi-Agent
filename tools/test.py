import subprocess
import os

result = subprocess.run(["echo","hello"])

print(result.stdout)