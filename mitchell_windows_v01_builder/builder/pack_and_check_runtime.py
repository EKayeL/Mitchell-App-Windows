"""Pack and validate Windows Conda environment; called on the Windows builder."""
from pathlib import Path
import sys
import zipfile


def check(archive):
    with zipfile.ZipFile(archive) as z:
        names = set(z.namelist())
        required = ('python.exe', 'pythonw.exe', 'Scripts/conda-unpack-script.py')
        missing = [name for name in required if name not in names]
        if missing:
            raise RuntimeError('Missing Windows runtime archive entries: ' + ', '.join(missing))
        if not any(n.lower().endswith('/rscript.exe') or n.lower() == 'rscript.exe' for n in names):
            raise RuntimeError('Rscript.exe missing from Windows runtime archive')
        for pkg in ('readxl', 'gridextra', 'venndiagram'):
            if not any(n.lower().endswith('/' + pkg + '/description') for n in names):
                raise RuntimeError('Built Windows R package missing from runtime: ' + pkg)
        bad = z.testzip()
        if bad:
            raise RuntimeError('Corrupt runtime ZIP entry: ' + bad)
    print('Runtime ZIP validated:', archive)


def main():
    if sys.argv[1] == 'pack':
        import conda_pack
        prefix, output = Path(sys.argv[2]), Path(sys.argv[3])
        conda_pack.pack(prefix=str(prefix), output=str(output), format='zip', verbose=True,
                        compress_level=6)
        check(output)
    elif sys.argv[1] == 'check':
        check(Path(sys.argv[2]))
    else:
        raise SystemExit('Usage: pack_and_check_runtime.py [pack ENV ZIP | check ZIP]')


if __name__ == '__main__':
    main()
