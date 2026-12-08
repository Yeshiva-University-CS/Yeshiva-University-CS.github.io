package com.dt.proxy.server.handlers.tcp;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.ObjectOutputStream;
import java.io.Serializable;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.apache.logging.log4j.LogManager;

import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;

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

import io.netty.channel.Channel;
import io.netty.channel.ChannelFuture;
import io.netty.channel.ChannelFutureListener;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelInboundHandlerAdapter;
import message.NodeMessage;
import message.ProxyMessage;

import org.apache.logging.log4j.Logger;

import com.dt.proxy.server.DTProxyServer;
import com.dt.proxy.server.FilterManager;
import com.dt.proxy.server.handlers.decoder.MsgDecoder;

public class OutgoingHandler extends ChannelInboundHandlerAdapter {
    private static final Logger logger = LogManager.getLogger(OutgoingHandler.class);

    private final Channel inboundChannel;
    private final FilterManager filterManager;

    public OutgoingHandler(Channel inboundChannel, FilterManager filterManager) {
        this.inboundChannel = inboundChannel;
        this.filterManager = filterManager;
    }

    @Override
    public void channelActive(ChannelHandlerContext ctx) {
        ctx.read();
    }

    @Override
    public void channelRead(final ChannelHandlerContext ctx, Object msg) {
        // logger.info("OutgoingHandler: channelRead: msg: {}", msg);
        Optional<ProxyMessage> optional;
        MsgDecoder msgDecoder = new MsgDecoder();
        List<Object> list = new ArrayList<>();
        msgDecoder.decode(ctx, (ByteBuf) msg, list);
        msg = list.get(0);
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
        String host = inboundChannel.attr(MsgDecoder.HOST).get();

        if (!(host.equals("0.0.0.0") || host.equals("localhost"))) {
            if (!host.equals(DTProxyServer.NODE_HOST)) {
                host = host + "-proxy";
            }
        }
        logger.info("OutgoingHandler: channelRead: address: {}", inboundChannel.remoteAddress());
        if (optional.isPresent()) {
            ProxyMessage finalProxyMessage = optional.get();
            NodeMessage nodeMsg = finalProxyMessage.getMessage();
            ByteBuf payload;
            if (nodeMsg.getDestination().getHost().equals(DTProxyServer.NODE_HOST)) {
                logger.info("Sending NodeMessage");
                payload = Unpooled.wrappedBuffer(serialize(nodeMsg));
            } else {
                logger.info("Sending ProxyMessage");
                payload = Unpooled.wrappedBuffer(serialize(finalProxyMessage));
            }
            inboundChannel.writeAndFlush(payload).addListener(new ChannelFutureListener() {
                @Override
                public void operationComplete(ChannelFuture future) {
                    if (future.isSuccess()) {
                        logger.info("Successfully sent message to client");
                    } else {
                        logger.info("Failed to send message to the client");
                    }
                }
            });
        }
    }

    @Override
    public void channelInactive(ChannelHandlerContext ctx) {
        IncomingHandler.closeOnFlush(inboundChannel);
    }

    @Override
    public void exceptionCaught(ChannelHandlerContext ctx, Throwable cause) {
        cause.printStackTrace();
        IncomingHandler.closeOnFlush(ctx.channel());
    }

    private byte[] serialize(Serializable obj) {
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
            logger.error("Error serializing object: " + obj.toString(), e);
            throw new RuntimeException("Error serializing object: " + obj.toString(), e);
        }
    }
}