How to run:

Package zookeeper into jar

run:
```bash
java -jar intro_zookeeper/target/intro_zookeeper-1.0-jar-with-dependencies.jar <zkConf.conf>
```

zkConf.conf is a file with zookeeper connection string, for example:
```
port=9000
peers=1,zoo1:9000;2,zoo2:9010;3,zoo3:9050;4,zoo4:9060
observers=5,zoo5:9070
peerEpoch=1
serverId=1
httpPort=8080
```

Port is port to communicate via tcp. udp is tcp + 2.
