package com.dt.proxy.server.handlers.udp;

import java.io.*;
import java.util.Optional;
import java.util.concurrent.Executors;
import java.util.concurrent.ThreadPoolExecutor;

import clusterconfig.Port;
import com.dt.proxy.server.DTProxyServer;
import com.dt.proxy.server.FilterManager;
import com.dt.proxy.server.handlers.decoder.MsgDecoder;

/*
 * Copyright 2012 The Netty Project
 *
 * The Netty Project licenses this file to you under the Apache License,
 * version 2.0 (the "License"); you may not use this file except in compliance
 * with the License. You may obtain a copy of the License at:
 *
 *   https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
 * WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
 * License for the specific language governing permissions and limitations
 * under the License.
 */

import io.netty.bootstrap.Bootstrap;
import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import io.netty.channel.Channel;
import io.netty.channel.ChannelFuture;
import io.netty.channel.ChannelFutureListener;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelInboundHandlerAdapter;
import io.netty.channel.ChannelOption;
import io.netty.channel.socket.nio.NioSocketChannel;
import message.NodeMessage;
import message.ProxyMessage;
import message.kafka.KafkaMessage;
import client.producer.DTKafkaProducer;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

public class IncomingHandler extends ChannelInboundHandlerAdapter {

    private static final Logger logger = LogManager.getLogger(IncomingHandler.class);
    private final ThreadPoolExecutor executor = (ThreadPoolExecutor) Executors.newCachedThreadPool();
    private final FilterManager filterManager = FilterManager.getInstance();
    private final DTKafkaProducer kafkaProducer = new DTKafkaProducer();

    private ChannelFuture f;

    @Override
    public void channelActive(ChannelHandlerContext ctx) {
        ctx.read();
    }

    @Override
    public void channelRead(final ChannelHandlerContext ctx, Object msg) throws IOException, InterruptedException {
        final Channel inboundChannel = ctx.channel();

        Optional<ProxyMessage> optional;

        if (msg instanceof NodeMessage nodeMessage) {
            logger.info("Received NodeMessage: {}", nodeMessage.toString());
            optional = filterManager.processMessage(nodeMessage);
        } else if (msg instanceof ProxyMessage proxyMessage) {
            logger.info("Received ProxyMessage: {}", proxyMessage.toString());
            optional = filterManager.processMessage(proxyMessage);
        } else {
            logger.error("Unknown message type: {}", msg.getClass().getName());
            throw new IllegalArgumentException("Unknown message type: " + msg.getClass().getName());
        }

        final Optional<ProxyMessage> finalOptional = optional;
        if (optional.isPresent()) {

            Runnable run = new Runnable() {
                @Override
                public void run() {
                    try {
                        ProxyMessage proxyMessage = finalOptional.get();
                        NodeMessage nodeMsg = proxyMessage.getMessage();

                        // if message to proxy use NioSocketChannel, else node use datagram
                        String host = nodeMsg.getDestination().getHost();
                        int port = nodeMsg.getDestination().getPort();

                        host = host + "-proxy";
                        port = 9000; // set to tcp port on other proxy

                        Bootstrap bootStrap = new Bootstrap();
                        bootStrap.group(inboundChannel.eventLoop());

                        proxyMessage.setProtocol(Port.Protocol.UDP);

                        bootStrap.channel(NioSocketChannel.class) // connect using tcp channel
                                .handler(new MsgDecoder())
                                .option(ChannelOption.AUTO_READ, false)
                                .option(ChannelOption.SO_KEEPALIVE, true);

                        logger.info("Connecting to udp: {}:{}", host, port);
                        f = bootStrap.connect(host, port);
                        f.await();
                        while (!f.isSuccess()) {
                            Thread.sleep(2000);
                            logger.info("Connection to {} failed, retrying...", host);
                            f = bootStrap.connect(host, port);
                            f.await();
                        }

                        logger.info("Connected to: {}:{}", host, port);
                        if (nodeMsg != null) {
                            ByteBuf payload;

                            KafkaMessage kafkaMessage = new KafkaMessage(nodeMsg.getSource(), nodeMsg.getDestination(),
                                    nodeMsg.getState(), nodeMsg.getMessageType());
                            kafkaProducer.sendMessage(DTProxyServer.NODE_HOST, kafkaMessage);
                            if (host.equals(DTProxyServer.NODE_HOST)) {
                                payload = Unpooled.wrappedBuffer(serialize(nodeMsg));
                            } else {
                                payload = Unpooled.wrappedBuffer(serialize(proxyMessage));
                            }

                            f.channel().writeAndFlush(payload);
                            f.await();
                            if (f.isSuccess()) {
                                logger.info("Sent message to: {}:{}", host, port);
                            } else {
                                logger.error("Failed to send message to: {}:{}", host, port);
                                throw new RuntimeException("Failed to send message to: " + host + ":" + port);
                            }
                            f.channel().close();
                        }

                    } catch (InterruptedException | IOException e) {
                        logger.error("Error sending message: " + e.getMessage(), e);
                        throw new RuntimeException(e);
                    }
                }

            };

            executor.execute(run);
        }

    }

    @Override
    public void channelInactive(ChannelHandlerContext ctx) {
        if (f != null) {
            if (f.channel() != null)
                closeOnFlush(f.channel());
        }
    }

    @Override
    public void exceptionCaught(ChannelHandlerContext ctx, Throwable cause) {
        cause.printStackTrace();
        closeOnFlush(ctx.channel());
    }

    /**
     * Closes the specified channel after all queued write requests are flushed.
     */
    static void closeOnFlush(Channel ch) {
        if (ch.isActive()) {
            ch.writeAndFlush(Unpooled.EMPTY_BUFFER).addListener(ChannelFutureListener.CLOSE);
        }
    }

    private byte[] serialize(Serializable obj) throws IOException {
        try {
            ByteArrayOutputStream byteOut = new ByteArrayOutputStream();
            ObjectOutputStream objOut = new ObjectOutputStream(byteOut);
            objOut.writeObject(obj);
            objOut.flush();
            byte[] bytes = byteOut.toByteArray();
            objOut.close();
            byteOut.close();
            return bytes;
        } catch (IOException e) {
            logger.error("Error serializing object: " + obj.toString());
            throw new IOException("Error serializing object: " + obj.toString(), e);
        }
    }
}