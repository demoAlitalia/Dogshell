cmake_minimum_required(VERSION 3.14)
project(dogagent_core C)

set(CMAKE_C_STANDARD 11)

# Platform detection
if(WIN32)
    add_definitions(-DDOGAGENT_WIN32)
elseif(APPLE)
    add_definitions(-DDOGAGENT_MACOS)
elseif(UNIX)
    add_definitions(-DDOGAGENT_LINUX)
endif()

# Option to use stub libsodium for testing
option(USE_SODIUM_STUB "Use libsodium stub for testing" ON)

if(USE_SODIUM_STUB)
    message(STATUS "Using libsodium stub for testing")
    set(SODIUM_INCLUDE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include)
    set(SODIUM_LIBRARIES "")
else()
    # Find real libsodium
    find_package(PkgConfig QUIET)
    if(PkgConfig_FOUND)
        pkg_check_modules(SODIUM QUIET libsodium)
    endif()

    if(NOT SODIUM_FOUND)
        find_path(SODIUM_INCLUDE_DIRS sodium.h
            PATHS /usr/local/include /usr/include /opt/homebrew/include
                  C:/libsodium/include "C:/Program Files/libsodium/include")
        find_library(SODIUM_LIBRARIES sodium
            PATHS /usr/local/lib /usr/lib /opt/homebrew/lib
                  C:/libsodium/lib/x64 "C:/Program Files/libsodium/lib/x64")

        if(NOT SODIUM_FOUND)
            message(FATAL_ERROR "libsodium not found. Install it or set USE_SODIUM_STUB=ON for testing")
        endif()
    endif()
endif()

message(STATUS "Sodium include: ${SODIUM_INCLUDE_DIRS}")
message(STATUS "Sodium libraries: ${SODIUM_LIBRARIES}")

# Source files (all modules)
set(SOURCES
    src/protocol.c
    src/crypto.c
    src/binding.c
    src/lan_discover.c
    src/tcp_conn.c
    src/p2p.c
    src/relay.c
    src/dogagent_core.c
)

# Shared library
add_library(dogagent SHARED ${SOURCES})
target_include_directories(dogagent PUBLIC include ${SODIUM_INCLUDE_DIRS})
if(SODIUM_LIBRARIES)
    target_link_libraries(dogagent ${SODIUM_LIBRARIES})
endif()

# Static library
add_library(dogagent_static STATIC ${SOURCES})
target_include_directories(dogagent_static PUBLIC include ${SODIUM_INCLUDE_DIRS})
if(SODIUM_LIBRARIES)
    target_link_libraries(dogagent_static ${SODIUM_LIBRARIES})
endif()

# Platform-specific libraries
if(WIN32)
    target_link_libraries(dogagent ws2_32 crypt32)
    target_link_libraries(dogagent_static ws2_32 crypt32)

    # Export symbols for DLL
    set_target_properties(dogagent PROPERTIES
        WINDOWS_EXPORT_ALL_SYMBOLS ON
        PREFIX "")
elseif(APPLE)
    target_link_libraries(dogagent "-framework CoreFoundation")
    target_link_libraries(dogagent_static "-framework CoreFoundation")
endif()

# Set output names
set_target_properties(dogagent PROPERTIES
    OUTPUT_NAME dogagent
    VERSION 1.0.0
    SOVERSION 1)

# Test executable (tests are in parent directory)
add_executable(test_protocol ${CMAKE_CURRENT_SOURCE_DIR}/../tests/test_protocol.c src/protocol.c)
target_include_directories(test_protocol PUBLIC include)

# Install
install(TARGETS dogagent dogagent_static test_protocol
    RUNTIME DESTINATION bin
    LIBRARY DESTINATION lib
    ARCHIVE DESTINATION lib)
install(DIRECTORY include/ DESTINATION include/dogagent)
