package edu.yu.cs.capstone;

import com.hazelcast.client.Client;
import com.hazelcast.client.ClientListener;
import com.hazelcast.client.HazelcastClient;
import com.hazelcast.core.HazelcastInstance;
import com.hazelcast.collection.ICollection;

public class BlotterServiceListener implements ClientListener
{
    private HazelcastInstance hzClient = HazelcastClient.newHazelcastClient();
    private ICollection<String> serverSet = hzClient.getSet( "availableServers" );
    
    BlotterServiceListener()
    {
        serverSet.addItemListener( new SetModListener(), true );
    }

    @Override
    public void clientConnected(Client client)
    {
        if(client.getName().startsWith("Gate"))
        {
            System.out.println("\n\nGATEWAY CLIENT CONNECTED " + client.getUuid() + "\n\n");
            String[] url = client.getName().split(":");
            serverSet.add(url[0] + ":" + url[1]);
            return;
        }
        else if(client.getName().startsWith("CDRS"))
        {
            System.out.println("\n\nCDRS CLIENT CONNECTED " + client.getUuid() + "\n\n");
            return;
        }
        else
        {
            System.out.println("\n\nBlotterService CLIENT CONNECTED " + client.getUuid() + "\n\n");
            String[] url = client.getName().split(":");
            serverSet.add(url[0] + ":" + url[1]);
        }
    }

    @Override
    public void clientDisconnected(Client client)
    {
        if(client.getName().startsWith("Gate"))
        {
            System.out.println("\n\nGATEWAY CLIENT DISCONNECTED " + client.getUuid() + "\n\n");
            String[] url = client.getName().split(":");
            serverSet.remove(url[0] + ":" + url[1]);
            return;
        }
        else if(client.getName().startsWith("CDRS"))
        {
            System.out.println("\n\nCDRS CLIENT DISCONNECTED " + client.getUuid() + "\n\n");
            return;
        }
        else
        {
            System.out.println("\n\nBlotterService CLIENT DISCONNECTED " + client.getUuid() + "\n\n");
            String[] url = client.getName().split(":");
            serverSet.remove(url[0] + ":" + url[1]);
        }
    }
}
