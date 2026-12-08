package edu.yu.cs.capstone;

import com.hazelcast.config.Config;
import com.hazelcast.config.InMemoryFormat;
import com.hazelcast.config.NearCacheConfig;
import com.hazelcast.core.Hazelcast;
import com.hazelcast.core.HazelcastInstance;
import com.hazelcast.cluster.MembershipEvent;
import com.hazelcast.cluster.MembershipListener;
import com.hazelcast.collection.ISet;
import java.util.Random;//just for testing

public class ClientServerMap
{
    
    public static void main(String[] args)
    {
        NearCacheConfig nearCacheConfig = new NearCacheConfig()
            .setInMemoryFormat(InMemoryFormat.BINARY)
            .setInvalidateOnChange(true);
    
        Config config = new Config();
        config.getMapConfig("clients")
            .setNearCacheConfig(nearCacheConfig);
        HazelcastInstance hz = Hazelcast.newHazelcastInstance(config);
        //Added everything below go over with everyone 

        ISet<String> blotterServices = hz.getSet("blotterServices");
        ConnectionListener connectionListener = new ConnectionListener(blotterServices);
        hz.getCluster().addMembershipListener(connectionListener);
        simulateJoiner(config); 
    }

    //Method purely for tests delete once I get it connected to the gateway
    private static void simulateJoiner(Config config) {
        Random random = new Random();
        int numberOfJoiners = 5 + random.nextInt(6); // Random number between 5 and 10

        for (int i = 0; i < numberOfJoiners; i++) {
            new Thread(() -> {
                HazelcastInstance hz = Hazelcast.newHazelcastInstance(config);
                System.out.println("Node joined.");
                
                try {
                    Thread.sleep(10000);  // Node runs for 10 seconds
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    System.err.println("Thread interrupted: " + e.getMessage());
                } finally {
                    hz.shutdown();
                    System.out.println("Node left.");
                }
            }).start();

            try {
                Thread.sleep(5000); // Stagger the start time of each node by 5 seconds
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                System.err.println("Main thread interrupted: " + e.getMessage());
            }
        }
    }

    public static class ConnectionListener implements MembershipListener //May need to make public still not sure
    {
        private ISet<String> services;

        public ConnectionListener(ISet<String> services) {
            this.services = services;
        }

        @Override
        public void memberAdded(MembershipEvent membershipEvent) {
            // Logic to add the BlotterService node ID or URL
            String nodeId = membershipEvent.getMember().getUuid().toString();
            services.add(nodeId);
            System.out.println("Node added: " + nodeId);
        }

        @Override
        public void memberRemoved(MembershipEvent membershipEvent)
        {
            // Logic to remove the BlotterService node ID or URL
            String nodeId = membershipEvent.getMember().getUuid().toString();
            services.remove(nodeId);
            System.out.println("Node removed: " + nodeId);
        }
    }
}