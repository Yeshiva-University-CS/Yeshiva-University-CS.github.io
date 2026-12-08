package com.dt.proxy.server;

import java.util.LinkedList;
import java.util.List;
import java.util.Optional;
import java.util.Queue;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.atomic.AtomicReference;

import command.FilterAction;
import command.FilterCommand;
import command.FilterTarget;
import message.NodeMessage;
import message.ProxyMessage;
import message.address.Address;
import message.impl.InetAddressImpl;
import message.kafka.KafkaMessage;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import client.producer.DTKafkaProducer;

public class FilterManager {

    private static final Logger logger = LogManager.getLogger(FilterManager.class);

    public static final FilterManager INSTANCE = new FilterManager();

    public static FilterManager getInstance() {
        return INSTANCE;
    }

    private final Queue<FilterCommand> filterCommandQueue;
    private final Queue<NodeMessage> nodeMessageQueue;
    private final AtomicReference<FilterAction> currentState;
    private final DTKafkaProducer kafkaProducer;

    /**
     * FilterManager is responsible for:
     * * maintaining a queue of FilterCommands
     * * maintaining a queue of NodeMessages
     * * maintaining a state of ACCEPT, DROP, or FREEZE
     * * processing ProxyMessages
     * * processing NodeMessages
     */

    protected FilterManager() {
        filterCommandQueue = new ConcurrentLinkedQueue<>();
        nodeMessageQueue = new ConcurrentLinkedQueue<>();
        currentState = new AtomicReference<>(FilterAction.ACCEPT);
        kafkaProducer = new DTKafkaProducer();
    }

    /**
     * Processes a ProxyMessage depending on the contents of said message
     * and the state of the FilterManager when the message is received.
     * 
     * @param proxyMessage
     * @return
     */
    public synchronized Optional<ProxyMessage> processMessage(ProxyMessage proxyMessage) {
        logger.info("Processing message: {}", proxyMessage);
        logger.info("Current state: {}", this.currentState.get());

        if(!this.filterCommandQueue.isEmpty()){
            logger.info("Current filter queue: {}", this.filterCommandQueue);
        }

        if (this.currentState.get() == FilterAction.DROP) {
            logger.info("Dropping message: {}", proxyMessage.getMessage());
            // apply any filters to self, drop all others
            processFilterCommands(proxyMessage.getFilterCommands());
            // drop message
            return Optional.empty();
        } else if (this.currentState.get() == FilterAction.FREEZE) {
            logger.info("Freezing message: {}", proxyMessage.getMessage());
            // apply any filters to self, drop all others
            processFilterCommands(proxyMessage.getFilterCommands());
            // queue message
            this.nodeMessageQueue.add(proxyMessage.getMessage());
            return Optional.empty();
        } else if ((proxyMessage.getFilterCommands() == null || proxyMessage.getFilterCommands().isEmpty())
                && proxyMessage.getMessage() != null) {
            logger.info("1: Adding existing filters from queue to message: {}", proxyMessage.getMessage());
            // build new proxy message with contents of queue
            //TODO this might throw a null pointer exception
            Integer messageType = proxyMessage.getMessage().getMessageType();
            ProxyMessage message = new ProxyMessage(proxyMessage.getMessage(),
                    getQueuedFilterCommands(messageType, proxyMessage.getMessage().getDestination().getHost()));

            logger.info("1: Sending new Proxy message with applied queue: {}", message);
            return Optional.of(message);
        } else if (proxyMessage.getMessage() != null && !proxyMessage.getFilterCommands().isEmpty()) {
            logger.info("2: Adding existing filters from queue to message: {}", proxyMessage.getMessage());
            // get commands in queue
            Integer messageType = proxyMessage.getMessage().getMessageType();
            List<FilterCommand> commands = getQueuedFilterCommands(messageType,
                    proxyMessage.getMessage().getDestination().getHost());

            // apply all self filters and convert all other filters to self
            commands.addAll(processFilterCommands(proxyMessage.getFilterCommands()));
            // build new message with contents of queue and incoming filters
            ProxyMessage message = new ProxyMessage(proxyMessage.getMessage(), commands);
            logger.info("2: Sending new Proxy message with applied queue: {}", message);
            return Optional.of(message);
        } else {
            logger.info("Applying self filters");
            // apply all self filters
            List<FilterCommand> commands = processFilterCommands(proxyMessage.getFilterCommands());
            // queue all remaining filters
            this.filterCommandQueue.addAll(commands);
            return Optional.empty();
        }
    }


    /**
     * Processes a NodeMessage by converting it to a ProxyMessage
     * 
     * @param nodeMessage
     * @return Optional ProxyMessage
     */

    public synchronized Optional<ProxyMessage> processMessage(NodeMessage nodeMessage) {
        return this.processMessage(new ProxyMessage(nodeMessage));
    }

    /**
     * Iterates over all commands in queue and:
     * * converts all commands to target of SELF
     * 
     * @return list of commands in Command Queue - now with target of SELF
     */

    private synchronized List<FilterCommand> getQueuedFilterCommands(Integer messageType, String currentDst) {
        logger.info("Getting queued filter commands for message type: {}", messageType);
        List<FilterCommand> filterCommands = new LinkedList<>();
        Queue<FilterCommand> tempQueue = new LinkedList<>();
        while (!this.filterCommandQueue.isEmpty()) {
            FilterCommand command = this.filterCommandQueue.poll();
            // iff there is a valid message type
            if(messageType != null){
                // if the message type does not match the command's message type
                boolean isGoingToAssignedNode = DTProxyServer.NODE_HOST.equals(currentDst);
                boolean filterIsForSelf = command.getTarget() == FilterTarget.SELF;
                if(command.getMessageType() != messageType || (isGoingToAssignedNode && filterIsForSelf)){
                    // store for now, don't return it
                    tempQueue.add(command);
                    continue;
                }
            }
            // convert to self
            command = new FilterCommand(command.getAction(), FilterTarget.SELF, command.getMessageType());
            filterCommands.add(command);
        }
        // put anything that didn't match the messageType back in the queue
        while(!tempQueue.isEmpty()){
            filterCommandQueue.add(tempQueue.poll());
        }
        logger.info("Returning queued filter commands: {}", filterCommands);
        return filterCommands;
    }

    /**
     * Iterates over filters and:
     * * applies all commands with target of SELF
     * * converts all other commands to SELF
     * 
     * @param filterCommands
     * @return list of commands with target of SELF
     */

    private synchronized List<FilterCommand> processFilterCommands(List<FilterCommand> filterCommands) {
        List<FilterCommand> commands = new LinkedList<>();
        if (filterCommands == null)
            return commands;
        for (FilterCommand command : filterCommands) {
            logger.info("Processing filter: {}", command.getAction());
            if (command.getTarget() == FilterTarget.SELF) {
                logger.info("Applying filter to self: {}", command.getAction());
                this.currentState.set(command.getAction());
                // send message to kafka as sentinel

                Address source = new InetAddressImpl()
                        .setHost(System.getenv("NODE") + "-sentinel")
                        .setPort(0);
                Address destination = new InetAddressImpl()
                        .setHost(System.getenv("NODE") + "-sentinel")
                        .setPort(0);

                this.kafkaProducer.sendMessage(System.getenv("NODE"),
                        new KafkaMessage(source, destination, 0, 0, true));
            } else {
                commands.add(new FilterCommand(command.getAction(), FilterTarget.SELF, command.getMessageType()));
            }
        }
        return commands;
    }

}
