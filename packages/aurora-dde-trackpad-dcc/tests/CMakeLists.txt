# SPDX-License-Identifier: GPL-3.0-or-later
find_package(Qt6 REQUIRED COMPONENTS Test)

add_executable(tst_trackpadclick tst_trackpadclick.cpp)
target_link_libraries(tst_trackpadclick PRIVATE trackpadclick Qt6::Test)
target_compile_definitions(tst_trackpadclick PRIVATE
    FAKE_HELPER="${CMAKE_CURRENT_SOURCE_DIR}/fake-helper"
    FAKE_PKEXEC="${CMAKE_CURRENT_SOURCE_DIR}/fake-pkexec")
add_test(NAME tst_trackpadclick COMMAND tst_trackpadclick)
set_tests_properties(tst_trackpadclick PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")
