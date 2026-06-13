#pragma once

#include <QMainWindow>
#include <QMenuBar>
#include <QStatusBar>
#include <QDockWidget>
#include <QTreeWidget>
#include <QTextEdit>
#include "viewport.h"
#include "core/commands/command_manager.h"

namespace vertex::gui {

class MainWindow : public QMainWindow {
    Q_OBJECT

public:
    explicit MainWindow(QWidget* parent = nullptr);
    ~MainWindow() override;

private:
    void SetupUI();
    void CreateMenus();
    void CreateDocks();
    void CreateStatusBar();

    // Menu Action Handlers
    void OnFileOpen();
    void OnFileSave();
    void OnUndo();
    void OnRedo();
    void OnAICreateScene();
    void OnCreateObject(const QString& objType);

private:
    // Core engine subsystems
    std::shared_ptr<graphics::VulkanRenderer> m_Renderer;
    std::unique_ptr<core::commands::CommandManager> m_CommandManager;

    // GUI Elements
    Viewport* m_Viewport{nullptr};
    QTreeWidget* m_HierarchyTree{nullptr};
    QTextEdit* m_LogConsole{nullptr};
};

} // namespace vertex::gui
