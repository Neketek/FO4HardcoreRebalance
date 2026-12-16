cmake_minimum_required(VERSION 3.24)

project(
    NeketekDamageThresholdRebalance
    VERSION 1.0.0
    LANGUAGES C CXX
)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include(FetchContent)

# CommonLibF4 (OG 1.10.163 + NG 1.10.984 via Address Library)
set(BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(ENABLE_FALLOUT_VR OFF CACHE BOOL "" FORCE)
FetchContent_Declare(
    CommonLibF4
    GIT_REPOSITORY https://github.com/alandtse/CommonLibF4.git
    GIT_TAG        15f504eacd90df1e586767c02f21a5f329c3f821
    GIT_SHALLOW    TRUE
    SOURCE_SUBDIR  CommonLibF4
)

# MinHook (runtime x64 detour without hardcoded prologue bytes)
FetchContent_Declare(
    minhook
    GIT_REPOSITORY https://github.com/TsudaKageyu/minhook.git
    GIT_TAG        v1.3.4
    GIT_SHALLOW    TRUE
)

FetchContent_MakeAvailable(CommonLibF4 minhook)

add_library(${PROJECT_NAME} SHARED
    src/pch.h
    src/constants.h
    src/config.h
    src/config.cpp
    src/damage_hook.h
    src/damage_hook.cpp
    src/main.cpp
)

target_precompile_headers(${PROJECT_NAME} PRIVATE src/pch.h)

target_link_libraries(${PROJECT_NAME} PRIVATE
    CommonLibF4::CommonLibF4
    minhook
)

if(MSVC)
    target_compile_options(${PROJECT_NAME} PRIVATE
        /W4
        /permissive-
        /Zc:preprocessor
        /EHsc
        /utf-8
    )
    target_compile_definitions(${PROJECT_NAME} PRIVATE
        UNICODE
        _UNICODE
        WIN32_LEAN_AND_MEAN
        NOMINMAX
    )
endif()

set_target_properties(${PROJECT_NAME} PROPERTIES
    OUTPUT_NAME "${PROJECT_NAME}"
    PREFIX ""
    SUFFIX ".dll"
)

# Copy built DLL directly into the mod's F4SE/Plugins folder
add_custom_command(TARGET ${PROJECT_NAME} POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E make_directory "${CMAKE_CURRENT_SOURCE_DIR}/F4SE/Plugins"
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "$<TARGET_FILE:${PROJECT_NAME}>"
        "${CMAKE_CURRENT_SOURCE_DIR}/F4SE/Plugins/${PROJECT_NAME}.dll"
    COMMENT "Copying ${PROJECT_NAME}.dll to F4SE/Plugins/"
)
