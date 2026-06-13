#pragma once

#include "command.h"
#include "core/logger.h"
#include <vector>
#include <memory>
#include <mutex>

namespace vertex::core::commands {

class CommandManager {
public:
    explicit CommandManager(size_t maxHistory = 100)
        : m_MaxHistory(maxHistory) {}

    void ExecuteCommand(std::unique_ptr<Command> command) {
        std::lock_guard<std::mutex> lock(m_Mutex);
        
        Logger::Info("Executing command: {}", command->GetName());
        command->Execute();
        
        m_UndoStack.push_back(std::move(command));
        m_RedoStack.clear(); // Clear redo stack on new operation
        
        if (m_UndoStack.size() > m_MaxHistory) {
            m_UndoStack.erase(m_UndoStack.begin());
        }
    }

    bool Undo() {
        std::lock_guard<std::mutex> lock(m_Mutex);
        if (m_UndoStack.empty()) {
            Logger::Warn("Undo stack is empty.");
            return false;
        }

        auto command = std::move(m_UndoStack.back());
        m_UndoStack.pop_back();

        Logger::Info("Undoing command: {}", command->GetName());
        command->Undo();

        m_RedoStack.push_back(std::move(command));
        return true;
    }

    bool Redo() {
        std::lock_guard<std::mutex> lock(m_Mutex);
        if (m_RedoStack.empty()) {
            Logger::Warn("Redo stack is empty.");
            return false;
        }

        auto command = std::move(m_RedoStack.back());
        m_RedoStack.pop_back();

        Logger::Info("Redoing command: {}", command->GetName());
        command->Redo();

        m_UndoStack.push_back(std::move(command));
        return true;
    }

    [[nodiscard]] bool CanUndo() const {
        std::lock_guard<std::mutex> lock(m_Mutex);
        return !m_UndoStack.empty();
    }

    [[nodiscard]] bool CanRedo() const {
        std::lock_guard<std::mutex> lock(m_Mutex);
        return !m_RedoStack.empty();
    }

    void Clear() {
        std::lock_guard<std::mutex> lock(m_Mutex);
        m_UndoStack.clear();
        m_RedoStack.clear();
        Logger::Info("Command history cleared.");
    }

private:
    size_t m_MaxHistory;
    std::vector<std::unique_ptr<Command>> m_UndoStack;
    std::vector<std::unique_ptr<Command>> m_RedoStack;
    mutable std::mutex m_Mutex;
};

} // namespace vertex::core::commands
