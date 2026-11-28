# cmake -DIN=<binary file> -DOUT=<file.c> -DNAME=<symbol> -P bin2c.cmake
# Writes `const unsigned char NAME[]` and `const unsigned long NAME_size`.
file(READ "${IN}" _hex HEX)
string(LENGTH "${_hex}" _len)
math(EXPR _bytes "${_len} / 2")
# 16 bytes per line, then every byte as 0xNN,
string(REGEX REPLACE "(................................)" "\\1\n" _hex "${_hex}")
string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," _body "${_hex}")
file(WRITE "${OUT}"
    "/* Generated from ${IN} by launcher/bin2c.cmake. Do not edit. */\n"
    "const unsigned char ${NAME}[] = {\n${_body}\n};\n"
    "const unsigned long ${NAME}_size = ${_bytes}ul;\n")
