package command;

public enum FilterAction {
    FREEZE, // Queue Messages
    DROP, // Drop Messages
    ACCEPT // Accept (those in queue and synchronous)
}
