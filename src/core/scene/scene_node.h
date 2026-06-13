#pragma once

#include <string>
#include <vector>
#include <memory>
#include <array>
#include <algorithm>

namespace vertex::core::scene {

enum class NodeType {
    Empty,
    Mesh,
    Camera,
    Light,
    Curve,
    VoxelVolume
};

struct Transform {
    std::array<float, 3> Translation{0.0f, 0.0f, 0.0f};
    std::array<float, 3> Rotation{0.0f, 0.0f, 0.0f}; // Euler angles in degrees
    std::array<float, 3> Scale{1.0f, 1.0f, 1.0f};
};

class SceneNode : public std::enable_shared_from_this<SceneNode> {
public:
    SceneNode(std::string name, NodeType type)
        : m_Name(std::move(name)), m_Type(type) {}

    virtual ~SceneNode() = default;

    // Hierarchy management
    void AddChild(const std::shared_ptr<SceneNode>& child) {
        child->m_Parent = weak_from_this();
        m_Children.push_back(child);
    }

    void RemoveChild(const std::shared_ptr<SceneNode>& child) {
        m_Children.erase(
            std::remove(m_Children.begin(), m_Children.end(), child),
            m_Children.end()
        );
    }

    // Getters and Setters
    [[nodiscard]] const std::string& GetName() const { return m_Name; }
    void SetName(std::string name) { m_Name = std::move(name); }

    [[nodiscard]] NodeType GetType() const { return m_Type; }
    [[nodiscard]] const Transform& GetTransform() const { return m_Transform; }
    void SetTransform(const Transform& transform) { m_Transform = transform; }

    [[nodiscard]] std::shared_ptr<SceneNode> GetParent() const { return m_Parent.lock(); }
    [[nodiscard]] const std::vector<std::shared_ptr<SceneNode>>& GetChildren() const { return m_Children; }

    // USD compatibility interface
    [[nodiscard]] virtual std::string GetUSDPath() const {
        if (auto parent = GetParent()) {
            return parent->GetUSDPath() + "/" + m_Name;
        }
        return "/" + m_Name;
    }

private:
    std::string m_Name;
    NodeType m_Type;
    Transform m_Transform;
    
    std::weak_ptr<SceneNode> m_Parent;
    std::vector<std::shared_ptr<SceneNode>> m_Children;
};

} // namespace vertex::core::scene
