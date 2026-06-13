#include "viewport.h"
#include "core/logger.h"

namespace vertex::gui {

Viewport::Viewport(QWidget* parent)
    : QWidget(parent) {
    // Inform Qt that this widget will render directly to the screen using Vulkan
    setAttribute(Qt::WA_PaintOnScreen, true);
    setAttribute(Qt::WA_NoSystemBackground, true);
    setUpdatesEnabled(false); // We control redraw and refresh loops manually
}

Viewport::~Viewport() = default;

void Viewport::SetRenderer(std::shared_ptr<graphics::VulkanRenderer> renderer) {
    m_Renderer = renderer;
}

void Viewport::paintEvent(QPaintEvent* event) {
    Q_UNUSED(event);
    if (m_Renderer) {
        m_Renderer->BeginFrame();
        // Drawing scene hierarchy happens here
        m_Renderer->EndFrame();
    }
}

void Viewport::resizeEvent(QResizeEvent* event) {
    QWidget::resizeEvent(event);
    if (m_Renderer && m_IsInitialized) {
        m_Renderer->Resize(static_cast<uint32_t>(event->size().width()), 
                           static_cast<uint32_t>(event->size().height()));
    }
}

void Viewport::showEvent(QShowEvent* event) {
    QWidget::showEvent(event);
    if (m_Renderer && !m_IsInitialized) {
        // Retreive the OS-specific native window handle (HWND on Windows, NSView on macOS, X11 Window on Linux)
        void* windowHandle = reinterpret_cast<void*>(winId());
        m_Renderer->Initialize(windowHandle, 
                               static_cast<uint32_t>(width()), 
                               static_cast<uint32_t>(height()));
        m_IsInitialized = true;
    }
}

} // namespace vertex::gui
