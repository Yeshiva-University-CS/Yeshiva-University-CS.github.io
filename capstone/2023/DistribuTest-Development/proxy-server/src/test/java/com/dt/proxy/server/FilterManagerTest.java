package com.dt.proxy.server;

import static org.junit.Assert.assertEquals;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.junit.Test;

import command.FilterAction;
import command.FilterCommand;
import command.FilterTarget;
import message.NodeMessage;
import message.ProxyMessage;
import message.address.Address;

public class FilterManagerTest {
    @Test
    public void testNulls() {
        FilterManager filterManager = new FilterManager();
        ProxyMessage proxyMessage = new ProxyMessage(null, null);
        filterManager.processMessage(proxyMessage);

        proxyMessage = new ProxyMessage(null, new ArrayList<>());
        filterManager.processMessage(proxyMessage);

        proxyMessage = new ProxyMessage(null, List.of(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0)));
        filterManager.processMessage(proxyMessage);

        proxyMessage = new ProxyMessage(new TestNodeMessage(),
                List.of(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0)));
    }

    @Test
    public void dropMessagesAndReturnToAccept() {
        FilterManager filterManager = new FilterManager();
        ProxyMessage proxyMessage = new ProxyMessage(null,
                List.of(new FilterCommand(FilterAction.DROP, FilterTarget.SELF,0)));

        assertEquals(Optional.empty(), filterManager.processMessage(proxyMessage));

        ProxyMessage acceptMessage = new ProxyMessage(null,
                List.of(new FilterCommand(FilterAction.ACCEPT, FilterTarget.SELF,0)));

        filterManager.processMessage(acceptMessage);

        proxyMessage = new ProxyMessage(new TestNodeMessage());
        assertEquals(Optional.of(proxyMessage), filterManager.processMessage(proxyMessage));
    }

    public class TestNodeMessage implements NodeMessage {

        @Override
        public Address getDestination() {
            throw new UnsupportedOperationException("Unimplemented method 'getDestination'");
        }

        @Override
        public int getState() {
            throw new UnsupportedOperationException("Unimplemented method 'getState'");
        }

        @Override
        public byte[] getMessagePayload() {
            throw new UnsupportedOperationException("Unimplemented method 'getMessagePayload'");
        }

        @Override
        public byte[] getNetworkPayload() {
            throw new UnsupportedOperationException("Unimplemented method 'getNetworkPayload'");
        }

        @Override
        public Address getSource() {
            throw new UnsupportedOperationException("Unimplemented method 'getSource'");
        }

        @Override
        public int getMessageType() {
            // TODO Auto-generated method stub
            throw new UnsupportedOperationException("Unimplemented method 'getMessageType'");
        }
    }
}
