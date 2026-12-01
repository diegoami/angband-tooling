# Loaded at the end of the exported Angband project's CMakeLists.txt.
# Adapted from angband-scenario-creator's scenario-targets.cmake: the
# fixture sources live in this build's own fixture/ directory so the
# runner can refresh them for any scenario, including user-authored ones,
# with an incremental rebuild.
foreach(phase IN ITEMS savegen saveplay)
    add_executable(scenario-${phase} "${CMAKE_CURRENT_BINARY_DIR}/fixture/${phase}.c"
        $<TARGET_OBJECTS:OurCoreLib> $<TARGET_OBJECTS:OurUnitTestLib>)
    target_include_directories(scenario-${phase} PRIVATE src src/tests)
    target_compile_definitions(scenario-${phase} PRIVATE ALLOW_BORG)
    target_link_libraries(scenario-${phase} PRIVATE ${ANGBAND_CORE_LINK_LIBRARIES})
endforeach()
add_compile_definitions(PRIVATE_USER_PATH="${CMAKE_CURRENT_BINARY_DIR}/user")
