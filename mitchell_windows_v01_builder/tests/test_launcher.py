import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'builder'))
import windows_launcher as wl


class LauncherTests(unittest.TestCase):
    def test_checksum_and_extract(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            z = p / wl.RUNTIME_ZIP_NAME
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('Scripts/conda-unpack-script.py', 'print("ok")')
                f.writestr('python.exe', 'placeholder')
            checksum = p / 'runtime.sha256'
            checksum.write_text(hashlib.sha256(z.read_bytes()).hexdigest() + '  runtime-win-64.zip')
            wl.verify_hash(z, checksum)
            wl.extract_runtime(z, p / 'extracted')
            self.assertTrue((p / 'extracted' / 'python.exe').is_file())
            self.assertTrue(wl.unpack_script(p / 'extracted').is_file())

    def test_reject_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            z = p / 'bad.zip'
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('../escaping.txt', 'bad')
            with self.assertRaisesRegex(RuntimeError, 'Unsafe'):
                wl.extract_runtime(z, p / 'target')

    def test_program_separation(self):
        root = Path(__file__).resolve().parents[1]
        self.assertFalse(any(p.name.lower().startswith('cosinor') for p in (root / 'app' / 'assets').iterdir()))
        self.assertTrue((root / 'app' / 'assets' / 'QB_Breathing_Tag_Updated_Fin.Rmd').exists())


if __name__ == '__main__':
    unittest.main()
