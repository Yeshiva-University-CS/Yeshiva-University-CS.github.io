package command;

public enum FilterTarget {
    SELF, // Filter is applied immediately to current proxy
    SENDER, // Filter applied to the next proxy from which the current proxy receives a
            // message
    RECEIVER // Filter applied to next node to which the current proxy sends a message
}
