# OpenFOAM 12 (blueCFD-Core 2024-1) environment for Git Bash on Windows
export BC=C:/blueCFD-Core-2024-1 b=/c/blueCFD-Core-2024-1
export WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=12 WM_PROJECT_DIR=$BC/OpenFOAM-12 WM_OPTIONS=mingw_w64Gcc122DPInt32Opt
export FOAM_ETC=$WM_PROJECT_DIR/etc FOAM_SIGFPE=1 MPI_BUFFER_SIZE=20000000 USER=ofuser WM_PROJECT_USER_DIR=$BC/ofuser-of12
export FOAM_LIBBIN=$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib
_p=$b/OpenFOAM-12/platforms/$WM_OPTIONS; _t=$b/ThirdParty-12/platforms
export PATH="$_p/bin:$_p/lib/MS-MPI-10.1.2:$_p/lib:$_t/$WM_OPTIONS/lib/MS-MPI-10.1.2:$_t/$WM_OPTIONS/lib:$_t/mingw_w64Gcc122DPInt32/lib/MS-MPI-10.1.2:$_t/mingw_w64Gcc122DPInt32/lib:$_t/mingw_w64Gcc122/MS-MPI-10.1.2/lib:$_t/mingw_w64x86_64-w64-mingw32/gcc-12.2.0/bin:$b/msys64/mingw64/bin:$PATH:$_p/lib/dummy"
export MPIEXEC="/c/Program Files/Microsoft MPI/Bin/mpiexec.exe"
