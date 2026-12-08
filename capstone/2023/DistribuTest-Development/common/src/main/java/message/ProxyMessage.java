package message;

import java.io.Serializable;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

import clusterconfig.Port;
import command.FilterCommand;

public final class ProxyMessage implements Serializable {
    private NodeMessage message;
    private List<FilterCommand> filterCommands;
    private Port.Protocol protocol;

    public ProxyMessage(NodeMessage message) {
        this.message = message;
        this.filterCommands = Collections.emptyList();
    }

    public ProxyMessage(NodeMessage message, List<FilterCommand> filterCommands) {
        this.message = message;
        this.filterCommands = filterCommands;
    }

    public void setProtocol(Port.Protocol protocol) {
        this.protocol = protocol;
    }

    public Port.Protocol getProtocol() {
        return protocol;
    }

    public NodeMessage getMessage() {
        return message;
    }

    public List<FilterCommand> getFilterCommands() {
        return filterCommands;
    }

    @Override
    public String toString() {
        return "ProxyMessage{" +
                "message=" + message +
                ", filterCommands=" + filterCommands +
                ", protocol=" + protocol +
                '}';
    }

    @Override
    public boolean equals(Object obj) {
        if (this == obj) {
            return true;
        }
        if (obj == null || getClass() != obj.getClass()) {
            return false;
        }

        ProxyMessage that = (ProxyMessage) obj;

        if (message != null ? !message.equals(that.message) : that.message != null) {
            return false;
        }
        return filterCommands != null ? filterCommands.equals(that.filterCommands) : that.filterCommands == null;
    }

    @Override
    public int hashCode() {
        return Objects.hash(message, filterCommands);
    }
}