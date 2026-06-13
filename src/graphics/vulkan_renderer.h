#pragma once

#include "core/logger.h"
#include "core/scene/scene_node.h"
#include <vulkan/vulkan.h>
#include <vector>
#include <memory>

#ifdef _WIN32
#include <vulkan/vulkan_win32.h>
#endif

namespace vertex::graphics {

class VulkanRenderer {
public:
    VulkanRenderer();
    ~VulkanRenderer();

    // Initialization and shutdown
    bool Initialize(void* windowHandle, uint32_t width, uint32_t height);
    void Shutdown();

    // Rendering frame loop
    void BeginFrame();
    void RenderScene(const std::shared_ptr<vertex::core::scene::SceneNode>& rootNode);
    void EndFrame();

    // Event handlers
    void Resize(uint32_t width, uint32_t height);

    // Getters for Vulkan states
    [[nodiscard]] VkInstance GetInstance() const { return m_Instance; }
    [[nodiscard]] VkDevice GetDevice() const { return m_Device; }
    [[nodiscard]] VkPhysicalDevice GetPhysicalDevice() const { return m_PhysicalDevice; }

private:
    bool CreateInstance();
    bool PickPhysicalDevice();
    bool CreateLogicalDevice();
    bool CreateSwapChain(void* windowHandle, uint32_t width, uint32_t height);
    void CleanupSwapChain();

private:
    VkInstance m_Instance{VK_NULL_HANDLE};
    VkPhysicalDevice m_PhysicalDevice{VK_NULL_HANDLE};
    VkDevice m_Device{VK_NULL_HANDLE};
    VkQueue m_GraphicsQueue{VK_NULL_HANDLE};
    VkQueue m_PresentQueue{VK_NULL_HANDLE};

    VkSwapchainKHR m_SwapChain{VK_NULL_HANDLE};
    VkFormat m_SwapChainImageFormat;
    VkExtent2D m_SwapChainExtent;
    std::vector<VkImage> m_SwapChainImages;
    std::vector<VkImageView> m_SwapChainImageViews;

    uint32_t m_Width{0};
    uint32_t m_Height{0};
    bool m_IsInitialized{false};
};

} // namespace vertex::graphics
