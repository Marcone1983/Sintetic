import subprocess, tempfile, os, shlex, time
from dataclasses import dataclass
@dataclass
class RunResult:
    passed: bool
    logs: str
    exit_code: int

class Runner:
    def __init__(self, python_bin='python3', node_bin='node'):
        self.python_bin = python_bin
        self.node_bin = node_bin

    def run_python(self, code: str, tests: str | None = None, timeout: int = 10) -> RunResult:
        td = tempfile.mkdtemp(prefix='sia_')
        code_path = os.path.join(td, 'app.py')
        with open(code_path, 'w', encoding='utf-8') as f:
            f.write(code)
        try:
            if tests:
                test_path = os.path.join(td, 'test_app.py')
                with open(test_path, 'w', encoding='utf-8') as f:
                    f.write(tests)
                p = subprocess.run([self.python_bin, '-m', 'pytest', '-q', td], capture_output=True, text=True, timeout=timeout)
                logs = p.stdout + '\n' + p.stderr
                return RunResult(passed=(p.returncode==0), logs=logs, exit_code=p.returncode)
            else:
                p = subprocess.run([self.python_bin, code_path], capture_output=True, text=True, timeout=timeout)
                logs = p.stdout + '\n' + p.stderr
                return RunResult(passed=(p.returncode==0), logs=logs, exit_code=p.returncode)
        except subprocess.TimeoutExpired as e:
            return RunResult(passed=False, logs=f"TIMEOUT: {str(e)}", exit_code=124)
        except Exception as e:
            return RunResult(passed=False, logs=str(e), exit_code=1)
