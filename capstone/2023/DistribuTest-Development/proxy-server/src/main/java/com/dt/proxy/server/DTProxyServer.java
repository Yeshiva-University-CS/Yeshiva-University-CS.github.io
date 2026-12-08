package com.dt.proxy.server;

import com.dt.proxy.server.customchannels.UdpChannel;
import com.dt.proxy.server.customchannels.UdpServerChannel;
import com.dt.proxy.server.handlers.decoder.MsgDecoder;

import io.netty.bootstrap.ServerBootstrap;
import io.netty.channel.*;
import io.netty.channel.nio.NioEventLoopGroup;
import io.netty.channel.socket.SocketChannel;
import io.netty.channel.socket.nio.NioServerSocketChannel;
import io.netty.handler.logging.LogLevel;
import io.netty.handler.logging.LoggingHandler;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

public class DTProxyServer implements ProxyServer {

    private static final Logger logger = LogManager.getLogger(DTProxyServer.class);

    public static final String NODE_HOST = System.getenv("NODE") != null ? System.getenv("NODE") : "localhost";

    private final int serverTcpPort;
    private final int serverUdpPort;

    public DTProxyServer() {
        this.serverTcpPort = 9000;
        this.serverUdpPort = 9001;
    }

    public DTProxyServer(int tcpPort, int udpPort) {
        this.serverTcpPort = tcpPort;
        this.serverUdpPort = udpPort;
    }

    @Override
    public void run() {
        System.setProperty("jdk.httpclient.connectionPoolSize", "64");
        logger.info("Starting DTProxyServer on TCP port {} and UDP port {}", serverTcpPort, serverUdpPort);

        EventLoopGroup bossGroup = new NioEventLoopGroup(1);
        EventLoopGroup workerGroup = new NioEventLoopGroup();

        try {
            ServerBootstrap serverBootstrap = new ServerBootstrap();
            ChannelFuture tcpFuture = serverBootstrap.group(bossGroup, workerGroup)
                    .channel(NioServerSocketChannel.class)
                    .handler(new LoggingHandler(LogLevel.INFO))
                    .childHandler(new ChannelInitializer<SocketChannel>() {
                        @Override
                        public void initChannel(SocketChannel ch) {
                            ch.pipeline()
                                    .addLast("msg-decoder",
                                            new MsgDecoder())
                                    .addLast("proxy-incoming",
                                            new com.dt.proxy.server.handlers.tcp.IncomingHandler());
                        }
                    }

                    )
                    .childOption(ChannelOption.AUTO_READ, false)
                    .bind(serverTcpPort).sync();

            ServerBootstrap bootstrap = new ServerBootstrap();
            ChannelFuture udpFuture = bootstrap.group(bossGroup, workerGroup)
                    .channel(UdpServerChannel.class)
                    .handler(new LoggingHandler(LogLevel.INFO))
                    .childHandler(new ChannelInitializer<UdpChannel>() {
                        @Override
                        public void initChannel(UdpChannel ch) {
                            ch.pipeline()
                                    .addLast("msg-decoder",
                                            new MsgDecoder())
                                    .addLast("proxy-incoming",
                                            new com.dt.proxy.server.handlers.udp.IncomingHandler());
                        }
                    }

                    )
                    .option(ChannelOption.AUTO_READ, false)
                    .bind(serverUdpPort).sync();

            tcpFuture.channel().closeFuture().sync();
            udpFuture.channel().closeFuture().sync();
        } catch (Exception e) {
            logger.error("DTProxyServer stopped with error: {}", e.getMessage(), e);
        } finally {
            bossGroup.shutdownGracefully();
            workerGroup.shutdownGracefully();
            logger.info("DTProxyServer stopped");
        }
    }
}
