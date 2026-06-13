#include "core/logger.h"
#include "gui/mainwindow.h"
#include <QApplication>

int main(int argc, char* argv[]) {
    // 1. Initialize high-performance spdlog logging
    vertex::core::Logger::Init();
    vertex::core::Logger::Info("Starting Vertex Studio Pro...");

    // 2. Initialize Qt Application context
    QApplication app(argc, argv);
    app.setApplicationName("Vertex Studio Pro");
    app.setApplicationVersion("0.1.0");
    app.setOrganizationName("Vertex");

    // 3. Instantiate and present the primary editor workspace
    vertex::gui::MainWindow mainWindow;
    mainWindow.show();

    // 4. Hand off execution to Qt event loop
    int result = app.exec();
    vertex::core::Logger::Info("Shutting down Vertex Studio Pro (Exit code: {}).", result);
    return result;
}
