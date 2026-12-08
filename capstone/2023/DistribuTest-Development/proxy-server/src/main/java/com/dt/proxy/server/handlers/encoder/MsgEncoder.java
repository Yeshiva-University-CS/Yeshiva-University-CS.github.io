package com.dt.proxy.server.handlers.encoder;

import io.netty.buffer.ByteBuf;
import io.netty.channel.ChannelHandlerContext;
import io.netty.handler.codec.MessageToByteEncoder;

import java.io.*;

public class MsgEncoder<T> extends MessageToByteEncoder<T> {

    @Override
    protected void encode(ChannelHandlerContext channelHandlerContext, T t, ByteBuf byteBuf) throws Exception {
        byte[] bytes = serialize(t);
        byteBuf.writeInt(bytes.length);
        byteBuf.writeBytes(bytes);
    }

    private byte[] serialize(T obj) throws Exception {
        ByteArrayOutputStream byteOut = new ByteArrayOutputStream();
        ObjectOutputStream objOut = new ObjectOutputStream(byteOut);
        objOut.writeObject(obj);
        objOut.flush();
        byte[] bytes = byteOut.toByteArray();
        objOut.close();
        byteOut.close();
        return bytes;
    }
}
