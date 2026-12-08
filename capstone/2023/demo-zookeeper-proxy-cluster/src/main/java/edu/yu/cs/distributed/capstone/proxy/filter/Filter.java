package edu.yu.cs.distributed.capstone.proxy.filter;

import edu.yu.cs.distributed.capstone.proxy.connection.Connection;

public interface Filter {
    boolean apply(Connection notification);
}
