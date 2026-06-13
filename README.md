# Vertex Studio Pro - Create Without Limits

Vertex Studio Pro is an enterprise-grade 3D creation suite designed to combine the precision of CAD software, the artistic flexibility of digital content creation (DCC) tools, and AI-powered workflows into a unified, high-performance platform.

---

## Technical Stack

* **Language**: C++23
* **UI Framework**: Qt 6
* **Graphics API**: Vulkan (Custom Renderer)
* **Scene Schema**: USD (Universal Scene Description)
* **Dependencies**: vcpkg (Package Manager)
* **Build System**: CMake

---

## Directory Structure

```text
src/
├── core/         - Logging, undo/redo command system, and scene-graph
├── graphics/     - Custom Vulkan render loop, materials, and GPU pipelines
├── geometry/     - Polygon, NURBS, curves, and voxel modeling interfaces
├── gui/          - Qt-based application layout and interactive viewport widget
├── ai/           - ONNX Runtime interface for asset creation and automation
└── simulation/   - Physical simulation bindings
```

---

## Building the Project

### Prerequisites
1. **Visual Studio 2022** (or GCC 13+ / Clang 16+)
2. **Vulkan SDK** (1.3+)
3. **Qt 6 SDK** (6.5+)
4. **vcpkg** package manager

### Configuration and Build
Configure using CMake with vcpkg integration toolchain:

```bash
cmake -B build -S . -DCMAKE_TOOLCHAIN_FILE=[path-to-vcpkg]/scripts/buildsystems/vcpkg.cmake
cmake --build build --config Release
```
