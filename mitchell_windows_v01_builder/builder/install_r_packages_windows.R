# Install Windows CRAN binary versions of the exact packages required by
# the bundled QBA, Venn and Manhattan helpers. Run once on Windows build host.
# Never executed for colleagues.
options(repos = c(CRAN = 'https://cloud.r-project.org'), timeout = 300)
packages <- c(
  'readxl', 'dplyr', 'tidyr', 'gridExtra', 'lubridate', 'openxlsx',
  'ggplot2', 'stringr', 'purrr', 'VennDiagram', 'tibble', 'ggrepel'
)
target <- file.path(R.home(), 'library')
if (!dir.exists(target)) dir.create(target, recursive=TRUE)
.libPaths(c(target, .libPaths()))
missing <- packages[!vapply(packages, function(p) file.exists(file.path(target, p, 'DESCRIPTION')), logical(1))]
if (length(missing)) {
  cat('Installing missing Windows R binaries: ', paste(missing, collapse=', '), '\n')
  # Conda R's .libPaths()[1] lies inside the environment and is included
  # by conda-pack, unlike a user-specific Documents/R library.
  install.packages(missing, lib=target, dependencies=c('Depends','Imports','LinkingTo'), type='binary', quiet=TRUE)
}
remaining <- packages[!vapply(packages, function(p) file.exists(file.path(target,p,'DESCRIPTION')) && requireNamespace(p,quietly=TRUE), logical(1))]
if (length(remaining)) stop('Windows R dependencies still missing: ',paste(remaining, collapse=', '))
cat('All R packages available. Libraries: ',paste(.libPaths(),collapse=' | '),'\n')
