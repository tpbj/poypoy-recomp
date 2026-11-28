# Linux -> Windows x86_64 cross build with a user-space MinGW-w64 toolchain
# (Debian gcc-mingw-w64 "posix" packages unpacked with dpkg -x; see
# BUILD_RELEASE.md). Wraps the framework's own cross toolchain file.
#   MINGW_HOME          directory holding bin/x86_64-w64-mingw32-gcc and root/usr/...
#   PSXRECOMP_FRAMEWORK the psxrecomp checkout
# Both come from the environment (scripts/package_windows.sh exports them).
if(NOT DEFINED ENV{MINGW_HOME} OR NOT DEFINED ENV{PSXRECOMP_FRAMEWORK})
  message(FATAL_ERROR "set MINGW_HOME and PSXRECOMP_FRAMEWORK (scripts/package_windows.sh does)")
endif()
set(_mh "$ENV{MINGW_HOME}")
include("$ENV{PSXRECOMP_FRAMEWORK}/cmake/toolchain-mingw-w64.cmake")
set(CMAKE_C_COMPILER   "${_mh}/bin/x86_64-w64-mingw32-gcc")
set(CMAKE_CXX_COMPILER "${_mh}/bin/x86_64-w64-mingw32-g++")
set(CMAKE_RC_COMPILER  "${_mh}/bin/x86_64-w64-mingw32-windres")
set(CMAKE_RANLIB       "${_mh}/bin/x86_64-w64-mingw32-ranlib")
set(CMAKE_AR           "${_mh}/bin/x86_64-w64-mingw32-ar")
set(CMAKE_STRIP        "${_mh}/bin/x86_64-w64-mingw32-strip")
set(CMAKE_FIND_ROOT_PATH "${_mh}/root/usr/x86_64-w64-mingw32")
