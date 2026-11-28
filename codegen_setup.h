/* Interface of codegen_setup.c: this title's settings for the framework's
 * first-run setup code (names of the environment variables and build targets
 * it uses). Stamped by the framework's project generator. The build switches
 * it on (PSX_SETUP_WIZARD in CMakeLists.txt) for the first-run game-data
 * prompt only: nothing is generated or rebuilt on a player's machine. */
#ifndef CODEGEN_SETUP_H
#define CODEGEN_SETUP_H

#include "recomp_launcher.h"

#ifdef __cplusplus
extern "C" {
#endif

void psx_game_codegen_setup_apply(RecompLauncherCGameInfo* gi);
void psx_game_codegen_relaunch_or_exit(const char* disc_path);
void psx_game_codegen_forward_if_built(int argc, char** argv);

#ifdef __cplusplus
}
#endif

#endif
