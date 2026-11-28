# Poy Poy native port: the build description of the game program.
#
# What gets built: one executable (PoyPoy_Recompiled) made of
#   - generated/         the game's own program, translated from MIPS to C
#                        (machine output; see generated/README.md)
#   - psxrecomp/runtime  the framework's PlayStation hardware runtime
#   - recomp-ui/         the framework's start screen
#   - launcher/          the Poy Poy part of the start screen
#   - mods/src/          the three optional game changes (off by default)
#
# Normal use is through scripts/build.sh, which calls the framework's
# "rebuild" command; that command configures this file with CMake + Ninja.
# See docs/BUILDING.md.
cmake_minimum_required(VERSION 3.20)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Path to psxrecomp")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR
        "PSXRecomp runtime is missing: ${PSXRECOMP_ROOT}/runtime/runtime.cmake\n"
        "This project expects the psxrecomp framework checkout at ${PSXRECOMP_ROOT}.\n"
        "Run: git submodule update --init --recursive\n"
        "If psxrecomp/ is not a submodule, set -DPSXRECOMP_ROOT=<path-to-psxrecomp>.")
endif()

project(PoyPoyRecomp LANGUAGES C CXX)

# The framework's first-run game-data prompt. Releases are compiled from the
# committed generated/ C, so nothing is generated or rebuilt on a player's
# machine. (Netplay is not enabled in this port.)
set(PSX_SETUP_WIZARD ON CACHE BOOL
    "Advertise first-run setup wizard + Generate & rebuild in recomp-ui" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

# This project's own mod catalogue (the "poypoy.revival" package). The
# framework stages it, together with its builtin psx.* packages, into
# <exe-dir>/mods/bundled, and refuses to configure if a catalogue exists here
# but is not declared. Never copy the catalogue into a build folder by hand.
set(PSX_PRELOADED_MODS "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded")
if(NOT IS_DIRECTORY "${PSX_PRELOADED_MODS}")
    set(PSX_PRELOADED_MODS "NONE")
endif()

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "${PSX_PRELOADED_MODS}"
    # Framework builtins a public release may not carry (the release packager
    # refuses them: psxrecomp/docs/RELEASING_A_TITLE.md, "Stage").
    EXCLUDE_BUILTIN_MODS
        psx.enhancement.cd-speed
        psx.enhancement.fast-loading
    ENABLE_SETUP_WIZARD
    WINDOW_TITLE "PoyPoy Recompiled"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    # 5 = one multitap (pads A-D are seats 1-4) plus the lone pad on the other
    # port. The framework compiles the multitap out below 5 (runtime/src/sio.c),
    # and Poy Poy needs it for 3 and 4 human players. game.toml keeps players = 4.
    MAX_PLAYERS 5
    APP_ICON "${CMAKE_CURRENT_SOURCE_DIR}/assets/psxrecomp.ico"
    # The committed game C (scripts/build.sh --regen rewrites it).
    GEN_MARKER "generated/SLUS_004.86_dispatch.c"
    GEN_FULL_GLOB "generated/SLUS_004.86_full_*.c"
    CODEGEN_SETUP_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/codegen_setup.c"
    # Start screen (saves, controls page): the Poy Poy part of it.
    LAUNCHER_SETUP_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/launcher/poypoy_launcher.c"
)

# Two files are compiled into the executable as byte arrays by
# launcher/bin2c.cmake, so that they are present on every platform and in
# every package:
#   completion/06-complete.mcd  the start screen's read-only "Complete game
#                               (100%)" save (the release tool refuses loose
#                               save files in a package)
#   config/keybinds.ini         the default keyboard layout, written beside
#                               the program on the first start
function(poypoy_embed _in _symbol)
    set(_out "${CMAKE_CURRENT_BINARY_DIR}/${_symbol}.c")
    add_custom_command(OUTPUT "${_out}"
        COMMAND ${CMAKE_COMMAND} "-DIN=${_in}" "-DOUT=${_out}"
            -DNAME=${_symbol} -P "${CMAKE_CURRENT_SOURCE_DIR}/launcher/bin2c.cmake"
        DEPENDS "${_in}" "${CMAKE_CURRENT_SOURCE_DIR}/launcher/bin2c.cmake"
        COMMENT "Embedding ${_in}"
        VERBATIM)
    target_sources(psx-runtime PRIVATE "${_out}")
endfunction()
poypoy_embed("${CMAKE_CURRENT_SOURCE_DIR}/completion/06-complete.mcd" poypoy_complete_save)
poypoy_embed("${CMAKE_CURRENT_SOURCE_DIR}/config/keybinds.ini" poypoy_default_keybinds)

# Windows: version resource of the executable (packaging/windows/).
include("${CMAKE_CURRENT_SOURCE_DIR}/packaging/windows/version_resource.cmake")

# The optional game changes (a trusted plugin; inert unless a feature of the
# preloaded package "poypoy.revival" is enabled). See docs/MODS.md.
target_sources(psx-runtime PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/mods/src/poypoy_revival.c")

# Stage the run-time configs next to the executable for direct launches from
# the build folder. Only files that exist are copied.
foreach(_PSX_RUNTIME_CONFIG game.toml game_options.toml)
    if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/${_PSX_RUNTIME_CONFIG}")
        add_custom_command(TARGET psx-runtime POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "${CMAKE_CURRENT_SOURCE_DIR}/${_PSX_RUNTIME_CONFIG}"
                "$<TARGET_FILE_DIR:psx-runtime>/${_PSX_RUNTIME_CONFIG}"
            COMMENT "Staging ${_PSX_RUNTIME_CONFIG}"
            VERBATIM)
    endif()
endforeach()
