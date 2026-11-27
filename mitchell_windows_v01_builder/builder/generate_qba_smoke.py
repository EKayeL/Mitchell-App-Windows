import pathlib
import sys

root = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
sys.path.insert(0, str(root))
import analysis_core as core

source = (root / 'assets' / 'QB_Breathing_Tag_Updated_Fin.Rmd').read_text(encoding='utf-8')
result = core.make_qba_script(source, pathlib.Path('C:/Temp/example.xlsx'), 'LD',
                              ['Quiet Breathing'], ['Acclimation'])
out.write_text(result, encoding='utf-8')
print('QBA R script generated')
