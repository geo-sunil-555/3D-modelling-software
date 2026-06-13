#pragma once

#include <string>

namespace vertex::core::commands {

class Command {
public:
    virtual ~Command() = default;
    
    virtual void Execute() = 0;
    virtual void Undo() = 0;
    virtual void Redo() { Execute(); }
    
    [[nodiscard]] virtual std::string GetName() const = 0;
    [[nodiscard]] virtual std::string GetDescription() const { return GetName(); }
};

} // namespace vertex::core::commands
