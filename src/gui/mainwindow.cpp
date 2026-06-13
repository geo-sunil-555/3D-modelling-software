#include "mainwindow.h"
#include "core/logger.h"
#include "core/commands/command.h"
#include <QMenuBar>
#include <QMenu>
#include <QAction>
#include <QStatusBar>
#include <QDockWidget>
#include <QVBoxLayout>
#include <QLabel>
#include <QPushButton>
#include <QDateTime>
#include <algorithm>
#include <memory>

namespace vertex::gui {

class CreateObjectCommand : public core::commands::Command {
public:
    CreateObjectCommand(QTreeWidget* hierarchyTree, QTextEdit* logConsole, std::string name, std::string objType)
        : m_HierarchyTree(hierarchyTree), m_LogConsole(logConsole), m_Name(std::move(name)), m_ObjType(std::move(objType)) {}

    void Execute() override {
        m_Item = new QTreeWidgetItem(m_HierarchyTree);
        m_Item->setText(0, QString::fromStdString(m_Name));
        m_Item->setText(1, QString::fromStdString(m_ObjType));
        m_Item->setText(2, QString::fromStdString("/" + m_Name));
        
        m_LogConsole->append(QString("[System] Executed CreateObjectCommand: Added %1 (%2)")
                             .arg(QString::fromStdString(m_Name), QString::fromStdString(m_ObjType)));
        core::Logger::Info("Created object {} of type {}", m_Name, m_ObjType);
    }

    void Undo() override {
        if (m_Item) {
            int index = m_HierarchyTree->indexOfTopLevelItem(m_Item);
            if (index != -1) {
                m_HierarchyTree->takeTopLevelItem(index);
                delete m_Item;
                m_Item = nullptr;
            }
            m_LogConsole->append(QString("[Undo] Reverted CreateObjectCommand: Removed %1")
                                 .arg(QString::fromStdString(m_Name)));
            core::Logger::Info("Undo creation of object {}", m_Name);
        }
    }

    [[nodiscard]] std::string GetName() const override {
        return "Create " + m_ObjType + ": " + m_Name;
    }

private:
    QTreeWidget* m_HierarchyTree;
    QTextEdit* m_LogConsole;
    std::string m_Name;
    std::string m_ObjType;
    QTreeWidgetItem* m_Item{nullptr};
};

MainWindow::MainWindow(QWidget* parent)
    : QMainWindow(parent) {
    core::Logger::Debug("MainWindow constructor started.");
    
    m_CommandManager = std::make_unique<core::commands::CommandManager>();
    m_Renderer = std::make_shared<graphics::VulkanRenderer>();

    SetupUI();
    CreateMenus();
    CreateDocks();
    CreateStatusBar();

    core::Logger::Info("MainWindow layout and visual styles established.");
}

MainWindow::~MainWindow() = default;

void MainWindow::SetupUI() {
    setWindowTitle("Vertex Studio Pro - Create Without Limits");
    resize(1280, 720);

    // Apply Premium DCC (Digital Content Creation) Dark-Mode Stylesheet
    std::string styleSheet = R"(
        QMainWindow {
            background-color: #1a1a1e;
        }
        QMenuBar {
            background-color: #0e0e11;
            color: #d1d1d6;
            border-bottom: 1px solid #2d2d34;
            padding: 4px;
        }
        QMenuBar::item {
            background-color: transparent;
            padding: 4px 10px;
            border-radius: 4px;
        }
        QMenuBar::item:selected {
            background-color: #5856d6;
            color: #ffffff;
        }
        QMenu {
            background-color: #0e0e11;
            color: #d1d1d6;
            border: 1px solid #2d2d34;
        }
        QMenu::item:selected {
            background-color: #5856d6;
            color: #ffffff;
        }
        QDockWidget {
            color: #e5e5ea;
            font-weight: bold;
        }
        QDockWidget::title {
            background-color: #0e0e11;
            padding: 6px;
            border-bottom: 1px solid #2d2d34;
        }
        QTreeView, QTextEdit {
            background-color: #111114;
            color: #d1d1d6;
            border: 1px solid #2d2d34;
            border-radius: 4px;
            padding: 4px;
        }
        QHeaderView::section {
            background-color: #0e0e11;
            color: #d1d1d6;
            padding: 4px;
            border: 1px solid #2d2d34;
        }
        QStatusBar {
            background-color: #0e0e11;
            color: #8e8e93;
            border-top: 1px solid #2d2d34;
        }
    )";
    setStyleSheet(QString::fromStdString(styleSheet));

    // Create and set central Vulkan Viewport
    m_Viewport = new Viewport(this);
    m_Viewport->SetRenderer(m_Renderer);
    setCentralWidget(m_Viewport);
}

void MainWindow::CreateMenus() {
    QMenuBar* menuBarPtr = menuBar();

    // File Menu
    QMenu* fileMenu = menuBarPtr->addMenu(tr("&File"));
    QAction* openAct = fileMenu->addAction(tr("&Open USD Scene..."), this, &MainWindow::OnFileOpen);
    openAct->setShortcut(QKeySequence::Open);
    QAction* saveAct = fileMenu->addAction(tr("&Save USD Scene"), this, &MainWindow::OnFileSave);
    saveAct->setShortcut(QKeySequence::Save);
    fileMenu->addSeparator();
    fileMenu->addAction(tr("E&xit"), this, &QWidget::close);

    // Edit Menu
    QMenu* editMenu = menuBarPtr->addMenu(tr("&Edit"));
    QAction* undoAct = editMenu->addAction(tr("&Undo"), this, &MainWindow::OnUndo);
    undoAct->setShortcut(QKeySequence::Undo);
    QAction* redoAct = editMenu->addAction(tr("&Redo"), this, &MainWindow::OnRedo);
    redoAct->setShortcut(QKeySequence::Redo);

    // Create Menu
    QMenu* createMenu = menuBarPtr->addMenu(tr("&Create"));

    QMenu* primitivesMenu = createMenu->addMenu(tr("Primitives"));
    QStringList primitivesList = {
        "Cube", "Pyramid", "Sphere", "Cylinder", "Cone", "Torus", "Capsule",
        "Plane", "Circle", "Tube", "Gear", "Spring", "Mobius Strip",
        "Dodecahedron", "Icosahedron", "Octahedron", "Tetrahedron", "Torus Knot", "Triangular Prism"
    };
    for (const QString& prim : primitivesList) {
        QAction* act = primitivesMenu->addAction(tr("Add %1").arg(prim));
        connect(act, &QAction::triggered, this, [this, prim]() { OnCreateObject(prim); });
    }

    QMenu* livingMenu = createMenu->addMenu(tr("Living Assets"));
    QStringList livingList = {
        "Tree", "Human (Biped)", "Dog (Quadruped)", "Fish", "Bird (Flight)", "Spider", "Snake", "Dinosaur"
    };
    for (const QString& liv : livingList) {
        QAction* act = livingMenu->addAction(tr("Add %1").arg(liv));
        connect(act, &QAction::triggered, this, [this, liv]() { OnCreateObject(liv); });
    }

    QMenu* nonlivingMenu = createMenu->addMenu(tr("Non-Living Assets"));
    QStringList nonlivingList = {
        "Rock", "Car", "Chair", "Building", "Table", "UFO", "Bicycle", "Teapot", "Lamp", "Sword"
    };
    for (const QString& nliv : nonlivingList) {
        QAction* act = nonlivingMenu->addAction(tr("Add %1").arg(nliv));
        connect(act, &QAction::triggered, this, [this, nliv]() { OnCreateObject(nliv); });
    }

    // AI Menu
    QMenu* aiMenu = menuBarPtr->addMenu(tr("&AI Assistant"));
    aiMenu->addAction(tr("Generate &Scene..."), this, &MainWindow::OnAICreateScene);
    aiMenu->addAction(tr("Auto-&Retopology..."));
    aiMenu->addAction(tr("Auto-&Rigging..."));
}

void MainWindow::CreateDocks() {
    // 1. Scene Hierarchy Tree Dock
    QDockWidget* hierarchyDock = new QDockWidget(tr("Scene Hierarchy"), this);
    hierarchyDock->setAllowedAreas(Qt::LeftDockWidgetArea | Qt::RightDockWidgetArea);
    
    m_HierarchyTree = new QTreeWidget(hierarchyDock);
    m_HierarchyTree->setHeaderLabels(QStringList() << tr("Entity Name") << tr("Type") << tr("USD Path"));
    
    // Populate simple initial stubs
    QTreeWidgetItem* rootItem = new QTreeWidgetItem(m_HierarchyTree);
    rootItem->setText(0, "usd_scene_root");
    rootItem->setText(1, "Empty");
    rootItem->setText(2, "/usd_scene_root");

    hierarchyDock->setWidget(m_HierarchyTree);
    addDockWidget(Qt::LeftDockWidgetArea, hierarchyDock);

    // 2. Logging and Output Console Dock
    QDockWidget* consoleDock = new QDockWidget(tr("Console Output"), this);
    consoleDock->setAllowedAreas(Qt::BottomDockWidgetArea);

    m_LogConsole = new QTextEdit(consoleDock);
    m_LogConsole->setReadOnly(true);
    m_LogConsole->append("[System] Vertex Studio Pro started. All engines online.");

    consoleDock->setWidget(m_LogConsole);
    addDockWidget(Qt::BottomDockWidgetArea, consoleDock);
}

void MainWindow::CreateStatusBar() {
    QStatusBar* status = statusBar();
    status->showMessage(tr("Vulkan API Active | Grid Snapping: ON | Frame: 0.016ms (60 FPS)"));
}

void MainWindow::OnFileOpen() {
    m_LogConsole->append("[System] Triggered: Open USD Scene File.");
    core::Logger::Info("File open dialog triggered.");
}

void MainWindow::OnFileSave() {
    m_LogConsole->append("[System] Triggered: Save USD Scene File.");
    core::Logger::Info("File save triggered.");
}

void MainWindow::OnUndo() {
    if (m_CommandManager->Undo()) {
        m_LogConsole->append("[Undo] Operation reverted successfully.");
    } else {
        m_LogConsole->append("[Undo] No actions in the undo stack.");
    }
}

void MainWindow::OnRedo() {
    if (m_CommandManager->Redo()) {
        m_LogConsole->append("[Redo] Operation re-applied successfully.");
    } else {
        m_LogConsole->append("[Redo] No actions in the redo stack.");
    }
}

void MainWindow::OnAICreateScene() {
    m_LogConsole->append("[AI Assistant] Processing Text-to-3D Scene Request...");
    core::Logger::Info("AI generation triggered.");
}

void MainWindow::OnCreateObject(const QString& objType) {
    qint64 timestamp = QDateTime::currentMSecsSinceEpoch() % 1000;
    std::string name = "mesh_" + objType.toLower().toStdString() + "_" + std::to_string(timestamp);
    
    // Clean spaces and special characters for name if any
    name.erase(std::remove_if(name.begin(), name.end(), [](char c) {
        return c == ' ' || c == '(' || c == ')';
    }), name.end());
    
    auto cmd = std::make_unique<CreateObjectCommand>(m_HierarchyTree, m_LogConsole, name, objType.toStdString());
    m_CommandManager->ExecuteCommand(std::move(cmd));
}

} // namespace vertex::gui
