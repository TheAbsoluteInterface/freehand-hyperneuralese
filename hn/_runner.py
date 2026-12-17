"""Child for checks.py. Only run on explicitly approved, trusted tests."""
import io
import json
from pathlib import Path
import sys
import unittest


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


class TracedResult(Result):
    """Keep only source locations reached by failures, never frame contents."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.failed_calls = set()
        self.failed_lines = set()
        self.failed_exceptions = set()

    def trace(self, frame, event, arg):
        if event == 'call':
            code = frame.f_code
            name = paths.get(code.co_filename)
            if name:
                self.current.add((name, code.co_firstlineno))
                if focus:
                    return self.line

    def line(self, frame, event, arg):
        if event == 'line':
            self.lines.add((paths[frame.f_code.co_filename], frame.f_lineno))
        elif event == 'exception':
            # If a guard condition itself raises, do not hide that source line.
            self.exceptions.add((paths[frame.f_code.co_filename], frame.f_lineno))
        return self.line

    def startTest(self, test):
        super().startTest(test)
        self.before = len(self.failures) + len(self.errors)
        self.current = set()
        self.lines = set()
        self.exceptions = set()
        self.previous = sys.gettrace() if focus else sys.getprofile()
        (sys.settrace if focus else sys.setprofile)(self.trace)

    def stopTest(self, test):
        (sys.settrace if focus else sys.setprofile)(self.previous)
        if len(self.failures) + len(self.errors) > self.before:
            self.failed_calls.update(self.current)
            self.failed_lines.update(self.lines)
            self.failed_exceptions.update(self.exceptions)
        super().stopTest(test)


if __name__ == '__main__':
    folder, destination, *extra = sys.argv[1:]
    focus = extra[1:] == ['focus']
    if extra:
        paths = {str(Path(p).absolute()): p for p in json.loads(Path(extra[0]).read_bytes())}
    sys.path.insert(0, str(Path.cwd()))
    suite = unittest.defaultTestLoader.discover(folder)
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2,
                                     resultclass=TracedResult if extra else Result)
    result = runner.run(suite)
    report = dict(tests=result.testsRun, passed=result.passed, log=stream.getvalue(),
                  failures=[t.id() for t, _ in result.failures + result.errors],
                  skipped=[(t.id(), reason) for t, reason in result.skipped],
                  expected_failures=[t.id() for t, _ in result.expectedFailures],
                  unexpected_successes=[t.id() for t in result.unexpectedSuccesses])
    if extra:
        if focus:
            report['lines'] = sorted(result.failed_lines)
            report["exceptions"] = sorted(result.failed_exceptions)
        report.update(calls=sorted(result.failed_calls), problems=[
            [t.id(), detail] for t, detail in result.failures + result.errors])
    Path(destination).write_text(json.dumps(report), encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)
