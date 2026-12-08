package command;

import java.io.Serializable;
import java.util.Objects;

public class FilterCommand implements Serializable {
    private FilterAction action;
    private FilterTarget target;
    private int messageType;

    public FilterCommand(FilterAction action, FilterTarget target, int messageType) {
        this.action = action;
        this.target = target;
        this.messageType = messageType;
    }

    public FilterAction getAction() {
        return action;
    }

    public FilterTarget getTarget() {
        return target;
    }

    public int getMessageType() {
        return messageType;
    }

    public void setMessageType(int messageType) {
        this.messageType = messageType;
    }

    public void setAction(FilterAction action) {
        this.action = action;
    }

    public void setTarget(FilterTarget target) {
        this.target = target;
    }

    @Override
    public String toString() {
        return "FilterCommand{" +
                "action=" + action +
                ", target=" + target +
                ", messageType=" + messageType +
                '}';
    }

    @Override
    public boolean equals(Object arg0) {
        if (arg0 == null) {
            return false;
        }
        if (arg0 == this) {
            return true;
        }
        if (!(arg0 instanceof FilterCommand)) {
            return false;
        }
        FilterCommand other = (FilterCommand) arg0;
        return this.action == other.action && this.target == other.target && this.messageType == other.messageType;
    }

    @Override
    public int hashCode() {
        return Objects.hash(action, target, messageType);
    }
}
