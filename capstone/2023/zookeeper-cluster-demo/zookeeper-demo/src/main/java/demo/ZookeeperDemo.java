package demo;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;

import java.util.Map;
import java.util.Properties;

import org.apache.zookeeper.server.ServerConfig;
import org.apache.zookeeper.server.ZooKeeperServerMain;
import org.apache.zookeeper.server.quorum.QuorumPeerConfig;
import org.apache.zookeeper.server.admin.AdminServer.AdminServerException;
import org.apache.zookeeper.server.quorum.QuorumPeerMain;

public class ZookeeperDemo {

    private static final QuorumPeerMain zooKeeperServer = new QuorumPeerMain();

    public static void main(String[] args) {
        // Start ZooKeeper Server to join the ensemble
        try {
            startZookeeper();
        } catch (Exception e) {
            System.out.println("--------------------------------");
            System.out.println("Failed to start ZooKeeper Server");
            System.out.println("--------------------------------");
            e.printStackTrace();
            System.exit(2);
        }
    }


    private static void startZookeeper() throws
            AdminServerException, IOException, QuorumPeerConfig.ConfigException {

        Properties zkProps = getPropertiesFromEnvironment();

        System.out.println("--------------------------------");
        System.out.println(zkProps);
        System.out.println("--------------------------------");

        String dataDir = zkProps.getProperty("dataDir");
        File dataDirFile = new File(dataDir);
        if (! dataDirFile.exists()) {
            dataDirFile.mkdirs();
            System.out.println("Created data directory: " + dataDir);
        }

        String dataLogDir = zkProps.getProperty("dataLogDir");
        File dataLogDirFile = new File(dataLogDir);
        if (! dataLogDirFile.exists()) {
            dataLogDirFile.mkdirs();
            System.out.println("Created data log directory: " + dataLogDir);
        }

        writeMyid(zkProps);

        File confFile = new File(dataDir + File.separator + "zoo" + zkProps.getProperty("myId") + ".conf");
        zkProps.remove("myId");
        try (FileOutputStream outputStream = new FileOutputStream(confFile)) {
            zkProps.store(outputStream, null);
        } catch (IOException e) {
            e.printStackTrace();
        }


        QuorumPeerConfig quorumConfig = new QuorumPeerConfig();

        try {
            quorumConfig.parse(confFile.getPath());
        } catch (QuorumPeerConfig.ConfigException e) {
            e.printStackTrace();
            throw new RuntimeException("Invalid quorum configuration", e);
        }

        zooKeeperServer.runFromConfig(quorumConfig);
    }



    // Get the properties from the environment variables,
    // using default values if those properties are not set in the current environment.
    private static Properties getPropertiesFromEnvironment() {
        Properties zkProps = new Properties();

        Map<String, String> environmentVariables = System.getenv();

        zkProps.setProperty("admin.enableServer",
                environmentVariables.getOrDefault("ENABLE_ADMIN_SERVER", "false"));
        zkProps.setProperty("maxCnxns",
                environmentVariables.getOrDefault("MAX_CNXNS", "5"));
        zkProps.setProperty("standaloneEnabled",
                environmentVariables.getOrDefault("ZOO_STANDALONE_ENABLED", "false"));
        zkProps.setProperty("tickTime",
                environmentVariables.getOrDefault("ZOO_TICK_TIME", "2000"));
        zkProps.setProperty("initLimit",
                environmentVariables.getOrDefault("ZOO_INIT_LIMIT", "5"));
        zkProps.setProperty("syncLimit",
                environmentVariables.getOrDefault("ZOO_SYNC_LIMIT", "2"));
        zkProps.setProperty("myId",
                environmentVariables.getOrDefault("ZOO_MY_ID", "1"));
        zkProps.setProperty("dataDir",
                environmentVariables.getOrDefault("ZOO_DATA_DIR", "/var/lib/zookeeper/"));
        zkProps.setProperty("dataLogDir",
                environmentVariables.getOrDefault("ZOO_DATA_LOG_DIR", "/var/log/zookeeper/"));
        zkProps.setProperty("clientPort",
                environmentVariables.getOrDefault("ZOO_CLIENT_PORT", "2181"));


        String serversStrings = environmentVariables.getOrDefault("ZOO_SERVERS","servers="
                                                                                + "server.1=zoo1:2888:3888;2181 "
                                                                                + "server.2=zoo2:2888:3888;2181 "
                                                                                + "server.3=zoo3:2888:3888;2181");
        String[] servers = serversStrings.split(" ");

        for (String server : servers) {
            zkProps.setProperty(server.split("=")[0], server.split("=")[1]);
        }

//        zkProps.setProperty("servers",
//                environmentVariables.getOrDefault("ZOO_SERVERS", "servers="
//                        + "server.1=zoo1:2888:3888;2181 "
//                        + "server.2=zoo2:2888:3888;2181 "
//                        + "server.3=zoo3:2888:3888;2181"));

        return zkProps;
    }



    private static void writeMyid(Properties zkProps) throws IOException {
        File dir = new File(zkProps.getProperty("dataDir"));
        if (!dir.exists()) {
            dir.mkdirs();
        }

        File file = new File(zkProps.getProperty("dataDir") + "/myid");

        if (!file.exists()) {
            file.createNewFile();
            FileOutputStream fos = new FileOutputStream(file);
            fos.write(zkProps.getProperty("myId").getBytes());
            fos.close();
        }

        new File(zkProps.getProperty("dataDir") + "/initialize").createNewFile();
    }
}
