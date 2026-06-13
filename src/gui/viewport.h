#pragma once

#include <QWidget>
#include <QResizeEvent>
#include "graphics/vulkan_renderer.h"

namespace vertex::gui {

class Viewport : public QWidget {
    Q_OBJECT

public:
    explicit Viewport(QWidget* parent = nullptr);
    ~Viewport() override;

    void SetRenderer(std::shared_ptr<graphics::VulkanRenderer> renderer);

protected:
    // Bypass Qt's standard 2D paint engine
    QPaintEngine* paintEngine() const override { return nullptr; }
    void paintEvent(QPaintEvent* event) override;
    void resizeEvent(QResizeEvent* event) override;
    void showEvent(QShowEvent* event) override;

private:
    std::shared_ptr<graphics::VulkanRenderer> m_Renderer;
    bool m_IsInitialized{false};
};

} // namespace vertex::gui
