#include "LXJNewClient.h"
#include "Modules/ModuleManager.h"

// Runtime module for the new-client minimal prototype. Registered by name only (no custom
// IModuleInterface yet): M1 has no startup/shutdown work.
IMPLEMENT_MODULE(FDefaultModuleImpl, LXJNewClient);
