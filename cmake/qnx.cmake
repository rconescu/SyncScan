# Licensed compiler required. Set CC to the exact discovered ABI compiler.
# Do not substitute a Linux ARM compiler: ELF ISA compatibility is insufficient.
set(CMAKE_SYSTEM_NAME QNX)
if(NOT DEFINED ENV{CC})
  message(FATAL_ERROR "Set CC to your licensed QNX compiler; ABI remains discovery-gated")
endif()
set(CMAKE_C_COMPILER "$ENV{CC}")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
