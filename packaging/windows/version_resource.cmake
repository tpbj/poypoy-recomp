# Windows only: a VERSIONINFO resource for the game executable (what Explorer
# shows under Properties > Details). Included from the top-level CMakeLists.txt
# after psxrecomp_add_game_runtime(psx-runtime ...), which enables the RC language.
if(WIN32 AND CMAKE_RC_COMPILER AND TARGET psx-runtime)
    set(_pp_ver "${PSX_GAME_VERSION}")
    if(NOT _pp_ver AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION")
        file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" _pp_ver LIMIT_COUNT 1)
    endif()
    string(STRIP "${_pp_ver}" _pp_ver)
    string(REGEX MATCH "^([0-9]+)\\.([0-9]+)\\.([0-9]+)" _pp_m "${_pp_ver}")
    if(_pp_m)
        set(POYPOY_VER_STRING "${_pp_ver}")
        set(POYPOY_VER_COMMA "${CMAKE_MATCH_1},${CMAKE_MATCH_2},${CMAKE_MATCH_3},0")
        configure_file("${CMAKE_CURRENT_LIST_DIR}/version.rc.in"
            "${CMAKE_CURRENT_BINARY_DIR}/poypoy_version.rc" @ONLY)
        # Separate object library, like the framework's icon and manifest: the
        # executable's quoted compile definitions do not survive windres.
        add_library(psx-runtime_version OBJECT "${CMAKE_CURRENT_BINARY_DIR}/poypoy_version.rc")
        target_sources(psx-runtime PRIVATE $<TARGET_OBJECTS:psx-runtime_version>)
        message(STATUS "poypoy: Windows version resource ${POYPOY_VER_STRING}")
    else()
        message(WARNING "poypoy: no usable version for the Windows version resource ('${_pp_ver}')")
    endif()
endif()
