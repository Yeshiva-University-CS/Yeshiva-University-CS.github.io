package edu.yu.cs.distributed.capstone.proxy.tcp.filter;

import edu.yu.cs.distributed.capstone.proxy.connection.Connection;
import edu.yu.cs.distributed.capstone.proxy.filter.Filter;

public class TCPFilter implements Filter {
    @Override
    public boolean apply(Connection notification) {
        return false;
    }
}
