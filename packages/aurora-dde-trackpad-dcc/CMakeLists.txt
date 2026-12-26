# SPDX-License-Identifier: GPL-3.0-or-later
cmake_minimum_required(VERSION 3.23)
project(aurora-dde-trackpad-dcc VERSION 0.1.0 LANGUAGES CXX)

# Also the plugin directory, the QML module and the translation prefix.
# Letters and digits only (dcc_install_plugin checks).
set(PLUGIN_NAME "auroraTrackpad")

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

include(GNUInstallDirs)
include(CTest)

set(TRACKPAD_HELPER "/usr/libexec/aurora-dde-trackpad/aurora-trackpad-click"
    CACHE STRING "Helper of the aurora-dde-trackpad package")
set(TRACKPAD_PKEXEC "/usr/bin/pkexec" CACHE STRING "pkexec")

find_package(Qt6 REQUIRED COMPONENTS Core Qml LinguistTools)
find_package(DdeControlCenter REQUIRED)

# The whole backend, without the Control Center: the tests link it too.
add_library(trackpadclick STATIC src/trackpadclick.cpp src/trackpadclick.h)
set_target_properties(trackpadclick PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_include_directories(trackpadclick PUBLIC src)
target_compile_definitions(trackpadclick PRIVATE
    TRACKPAD_HELPER="${TRACKPAD_HELPER}"
    TRACKPAD_PKEXEC="${TRACKPAD_PKEXEC}")
target_link_libraries(trackpadclick PUBLIC Qt6::Core)

add_library(${PLUGIN_NAME} MODULE src/plugin.cpp)
target_link_libraries(${PLUGIN_NAME} PRIVATE trackpadclick Dde::Control-Center Qt6::Core)

dcc_install_plugin(NAME ${PLUGIN_NAME} TARGET ${PLUGIN_NAME})
dcc_handle_plugin_translation(NAME ${PLUGIN_NAME})

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
