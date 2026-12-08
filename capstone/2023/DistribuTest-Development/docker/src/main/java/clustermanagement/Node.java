package clustermanagement;

import clusterconfig.DTNodeConfig;
import message.address.Address;

public class Node {
    private final String kafkaTopic;
    private final Address proxyAddress;
    private final DTNodeConfig config;

    public Node(String kafkaTopic, Address proxyAddress, DTNodeConfig config) {
        this.kafkaTopic = kafkaTopic;
        this.proxyAddress = proxyAddress;
        this.config = config;
    }

    public String getKafkaTopic() {
        return kafkaTopic;
    }

    public Address getProxyAddress(){
        return this.proxyAddress;
    }

    public DTNodeConfig getConfig(){
        return this.config;
    }

    @Override
    public String toString() {
        return "clustermanagement.Node{" +
                "proxyAddress=" + proxyAddress +
                ", config=" + config +
                '}';
    }
}
