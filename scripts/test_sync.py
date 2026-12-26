from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class SyncTests(unittest.TestCase):
    def test_historical_restoration_preserves_current_catalogue(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = root / 'app'
            fixture = app / 'tests/fixtures/test-diagrams.md'
            protocol = app / 'test-results/benchmarks/PROTOCOL.md'
            current = root / 'mdvu/data/test-diagrams-current.md'
            script = root / 'scripts/sync-app-docs.py'
            for path in (fixture, protocol, current, script):
                path.parent.mkdir(parents=True)
            shutil.copyfile(Path(__file__).with_name(script.name), script)
            current.write_bytes(b'current')
            fixture.write_bytes(b'archived')
            protocol.write_text('[Пример](../../tests/fixtures/test-diagrams.md)', encoding='utf-8')
            command = [sys.executable, str(script), str(app)]
            subprocess.run(command + ['--historical-protocol'], check=True)
            self.assertEqual(current.read_bytes(), b'current')
            self.assertEqual((root / 'mdvu/BENCHMARK-PROTOCOL.md').read_text(encoding='utf-8'),
                             '[Пример](test-diagrams.md)')
            fixture.write_bytes(b'new')
            subprocess.run(command, check=True)
            self.assertEqual(current.read_bytes(), b'new')
