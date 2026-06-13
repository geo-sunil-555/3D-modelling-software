cmake_minimum_required(VERSION 3.22)
project(VertexStudioPro LANGUAGES CXX)

# Require C++23 standard
set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Qt automatic compilation options
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTORCC ON)

# Find system or vcpkg dependencies
find_package(Qt6 REQUIRED COMPONENTS Core Widgets Gui)
find_package(Vulkan REQUIRED)
find_package(spdlog CONFIG REQUIRED)
find_package(nlohmann_json CONFIG REQUIRED)
find_package(assimp CONFIG REQUIRED)

# Global include directory
include_directories(${CMAKE_SOURCE_DIR}/src)

# Core Engine module (Logging, Commands, Scene Graph)
add_library(Core STATIC
    src/core/logger.h
    src/core/commands/command.h
    src/core/commands/command_manager.h
    src/core/scene/scene_node.h
)
target_link_libraries(Core PRIVATE spdlog::spdlog nlohmann_json::nlohmann_json)

# Graphics module (Vulkan rendering backend)
add_library(Graphics STATIC
    src/graphics/vulkan_renderer.h
    src/graphics/vulkan_renderer.cpp
)
target_link_libraries(Graphics PRIVATE Vulkan::Vulkan Core)

# Geometry module (Modeling algorithms)
add_library(Geometry STATIC
    src/geometry/geometry_engine.h
)
target_link_libraries(Geometry PRIVATE Core)

# UI module (Qt windows and Viewports)
add_library(Gui STATIC
    src/gui/viewport.h
    src/gui/viewport.cpp
    src/gui/mainwindow.h
    src/gui/mainwindow.cpp
)
target_link_libraries(Gui PRIVATE Qt6::Widgets Qt6::Gui Graphics Core)

# Main executable target
add_executable(VertexStudioPro src/main.cpp)
target_link_libraries(VertexStudioPro PRIVATE Gui Graphics Geometry Core)

# Compiler warning configurations
if(MSVC)
    target_compile_options(VertexStudioPro PRIVATE /W4)
else()
    target_compile_options(VertexStudioPro PRIVATE -Wall -Wextra)
endif()
