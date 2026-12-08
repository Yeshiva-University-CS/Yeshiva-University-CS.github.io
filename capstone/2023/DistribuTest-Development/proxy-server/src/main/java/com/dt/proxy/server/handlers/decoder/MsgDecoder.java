package com.dt.proxy.server.handlers.decoder;

import io.netty.buffer.ByteBuf;
import io.netty.channel.ChannelHandlerContext;
import io.netty.handler.codec.ByteToMessageDecoder;
import io.netty.util.AttributeKey;
import message.NodeMessage;
import message.ProxyMessage;
import message.address.Address;
import message.impl.NodeMessageImpl;

import java.io.ByteArrayInputStream;
import java.io.ObjectInputStream;
import java.util.List;

public class MsgDecoder extends ByteToMessageDecoder {

    public static final AttributeKey<String> HOST = AttributeKey.valueOf("HOST");
    public static final AttributeKey<Integer> PORT = AttributeKey.valueOf("PORT");
    private static final NodeMessage importWorkaround = new NodeMessageImpl();

    @Override
    public void decode(ChannelHandlerContext channelHandlerContext, ByteBuf byteBuf, List<Object> list) {
        int len = byteBuf.readableBytes();
        byte[] bytes = new byte[len];
        byteBuf.readBytes(bytes);
        Object obj = null;
        try {
            obj = deserialize(bytes);
        } catch (Exception e) {
            e.printStackTrace();
        }
        list.add(obj);

        Address destination = null;
        if (obj instanceof ProxyMessage) {
            destination = ((ProxyMessage) obj).getMessage().getDestination();
        } else if (obj instanceof NodeMessage) {
            destination = ((NodeMessage) obj).getDestination();
        }
        assert destination != null;
        channelHandlerContext.channel().attr(HOST).set(destination.getHost());
        channelHandlerContext.channel().attr(PORT).set(destination.getPort());
    }

    private Object deserialize(byte[] bytes) throws Exception {
        return new ObjectInputStream(new ByteArrayInputStream(bytes)).readObject();
    }
}
