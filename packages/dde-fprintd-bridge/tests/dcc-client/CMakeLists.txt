# SPDX-License-Identifier: GPL-3.0-or-later
#
# Builds the fingerprint client classes of dde-control-center, straight from
# its source tree, into a small command driven program, so that the bridge
# can be tested against the real consumer of its D-Bus API without a desktop
# session.  Works with the released 6.3.2, which only knows Enroll, and with
# the tree in which the enroll dialog asks for the finger; the latter also
# gets dcc-finger-dialog, the real dialog in an offscreen window.
#
#   cmake -S . -B build -DDCC_SOURCE_DIR=/path/to/dde-control-center-6.3.2
cmake_minimum_required(VERSION 3.18)
project(dcc-fingerprint-client CXX)

set(DCC_SOURCE_DIR "" CACHE PATH "dde-control-center source tree")
set(AUTH_DIR "${DCC_SOURCE_DIR}/src/plugin-authentication")
if(NOT EXISTS "${AUTH_DIR}/operation/charamangerworker.cpp")
    message(FATAL_ERROR "Set DCC_SOURCE_DIR to a dde-control-center source tree")
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Core Gui DBus)
find_package(Dtk6 REQUIRED COMPONENTS Core Gui)

file(STRINGS "${AUTH_DIR}/operation/fingerprintauthcontroller.h" FINGER_CHOICE
    REGEX "startEnrollFinger")
file(STRINGS "${AUTH_DIR}/operation/charamangermodel.h" THUMB_FINGERS
    REGEX "thumbFingersChanged")
file(STRINGS "${AUTH_DIR}/operation/charamangermodel.h" MAX_FINGERS
    REGEX "maxFingersChanged")

set(AUTH_SOURCES
    "${AUTH_DIR}/operation/abstractbiometriccontroller.cpp"
    "${AUTH_DIR}/operation/abstractbiometriccontroller.h"
    "${AUTH_DIR}/operation/charamangerdbusproxy.cpp"
    "${AUTH_DIR}/operation/charamangerdbusproxy.h"
    "${AUTH_DIR}/operation/charamangermodel.cpp"
    "${AUTH_DIR}/operation/charamangermodel.h"
    "${AUTH_DIR}/operation/charamangerworker.cpp"
    "${AUTH_DIR}/operation/charamangerworker.h"
    "${AUTH_DIR}/operation/fingerprintauthcontroller.cpp"
    "${AUTH_DIR}/operation/fingerprintauthcontroller.h"
)

add_executable(dcc-fingerprint-client main.cpp ${AUTH_SOURCES})
target_include_directories(dcc-fingerprint-client PRIVATE
    "${AUTH_DIR}" "${AUTH_DIR}/operation")
target_link_libraries(dcc-fingerprint-client PRIVATE
    Qt6::Core Qt6::Gui Qt6::DBus Dtk6::Core Dtk6::Gui)

if(THUMB_FINGERS)
    target_compile_definitions(dcc-fingerprint-client PRIVATE DCC_THUMB_FINGERS)
endif()

if(MAX_FINGERS)
    target_compile_definitions(dcc-fingerprint-client PRIVATE DCC_MAX_FINGERS)
endif()

if(FINGER_CHOICE)
    target_compile_definitions(dcc-fingerprint-client PRIVATE DCC_FINGER_CHOICE)

    find_package(Qt6 REQUIRED COMPONENTS Qml Quick QuickControls2 Test)
    add_executable(dcc-finger-dialog dialog.cpp ${AUTH_SOURCES})
    target_compile_definitions(dcc-finger-dialog PRIVATE
        DIALOG_QML="${AUTH_DIR}/qml/AddFingerDialog.qml")
    target_include_directories(dcc-finger-dialog PRIVATE
        "${AUTH_DIR}" "${AUTH_DIR}/operation")
    target_link_libraries(dcc-finger-dialog PRIVATE
        Qt6::Core Qt6::Gui Qt6::DBus Qt6::Qml Qt6::Quick Qt6::QuickControls2
        Qt6::Test Dtk6::Core Dtk6::Gui)
endif()
