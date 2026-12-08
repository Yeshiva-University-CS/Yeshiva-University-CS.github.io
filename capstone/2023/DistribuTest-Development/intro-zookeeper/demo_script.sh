#!/bin/bash

echo $'\n'
echo "["$(date +"%Y-%m-%d-%H-%M")"]" $'\n'
echo "= = = = = = = = = = = = = = = = = = = = = = = = = ="
echo "= = = = = = Starting Stage5 Demo Script = = = = = ="
echo "= = = = = = = = = = = = = = = = = = = = = = = = = ="$'\n'

##### Variables #######
declare -i GOSSIP=3
declare -i FAIL=$((10*GOSSIP))
declare -i CLEAN_UP=$((2*FAIL))
declare -i NUMBER_SERVERS=7
declare -i HTTP_PORT=8888
declare -a server_ids=(0 1 2 3 4 5 6 7)
declare -a udp_ports=(8000 8010 8020 8030 8040 8050 8060 8070)
declare -i gateway_id=7
declare -i leader_udp_port=8070
#######################


#### ======================= ####
#### (#1) Maven Compile/Test ####
#### ======================= ####
echo "- - - - - - Compiling: (mvn compile) - - - - - -"$'\n'
mvn -Dstyle.color=never compile
echo $'\n'

echo "= = = = = = = = = ="
echo "Running Maven Tests"
echo "= = = = = = = = = ="
echo $'\n'
mvn -Dstyle.color=never test
echo $'\n'
echo "= = = = = = = = = ="
echo "Finished Mvn Tests"
echo "= = = = = = = = = ="
echo $'\n'


#### ================================================================================ ####
#### (#2) Create a cluster of 7 nodes and one gateway, starting each in their own JVM ####
#### ================================================================================ ####
echo $'\n'
echo "= = = = = = = = = = = = = = = = = = = = ="
echo "Creating ZookeeperCluster / GatewayServer"
echo "= = = = = = = = = = = = = = = = = = = = ="
echo $'\n'

echo "Running:" $'\n'
for i in {0..7} ; do
  java -cp ./target/classes:. edu.yu.cs.com3800.stage5.Demo $i
done
sleep 5
echo "Started All servers"
echo $'\n'


#### =========================================================== ####
#### (#3) Wait for results of first election, list Server States ####
#### =========================================================== ####
sleep 5
while [ $(curl -s -w '%{http_code}' -o /dev/null http://localhost:$HTTP_PORT/get-states) -eq 400 ]
do
  sleep 3
done
LEADER_ID=$(curl -s http://localhost:$HTTP_PORT/leader)
echo $'\n'"Server STATES"
curl -s http://localhost:$HTTP_PORT/get-states
echo $'\n'
sleep 5


#### ================================================================ ####
#### (#4) Sending 9 Client Requests, waiting to receive all responses ####
#### ================================================================ ####
declare -i NUMBER_REQUESTS=9
echo "=================="
echo "Sending $NUMBER_REQUESTS Requests" $(date +"%H:%M:%S")
echo "=================="
java -cp ./target/classes:. edu.yu.cs.com3800.stage5.Client "$NUMBER_REQUESTS" "$HTTP_PORT" "-v"
echo $'\n'


#### ================================================================ ####
#### (#5) Kill -9 FOLLOWER JVM waiting FAIL time, list Server States  ####
#### ================================================================ ####
echo "Killing FOLLOWER ZooKeeperPeerServer ID-1 on port 8010" $(date +"%H:%M:%S")
pkill -9 -f "ZookeeperRunner 8010 1"
sleep $FAIL
sleep 10
echo $'\n'"Server STATES (FOLLOWER ZooKeeperPeerServer ID-1 on port 8010) should be dead"
curl -s http://localhost:$HTTP_PORT/get-states
echo $'\n'


#### =========================================================================== ####
#### (#6) Kill -9 LEADER JVM wait 1 second, send 9 Client Requests in background ####
#### =========================================================================== ####
echo "Killing LEADER ZooKeeperPeerServer ID-$LEADER_ID on port ${udp_ports[$LEADER_ID]}" $(date +"%H:%M:%S")
pkill -9 -f "ZookeeperRunner ${udp_ports[$LEADER_ID]} $LEADER_ID" # Kill Leader
sleep 1 # sleep 1 second / 1000 milliseconds
# Send 9 Client Requests in background
echo "====================================="
echo "Sending $NUMBER_REQUESTS More Requests in Background" $(date +"%H:%M:%S")
echo "====================================="
java -cp target/classes:. edu.yu.cs.com3800.stage5.Client "$NUMBER_REQUESTS" "$HTTP_PORT" "-v" &
echo $'\n'


#### ========================================================================================= ####
#### (#7) Wait for newly elected leader, print new Leader id, and wait for responses from (#6) ####
#### ========================================================================================= ####
sleep $FAIL
sleep 10
# Wait for newly elected Leader
while [ $(curl -s -w '%{http_code}' -o /dev/null http://localhost:$HTTP_PORT/get-states) -eq 400 ]
do
  sleep 3
done

# Second Leader
declare -i NEW_LEADER=$(curl -s http://localhost:$HTTP_PORT/leader)
echo "Newly Elected Leader: ZooKeeperPeerServer ID-$NEW_LEADER on port ${udp_ports[$NEW_LEADER]}"
echo "Server STATES (Previous Leader ZooKeeperPeerServer ID-$LEADER_ID on port ${udp_ports[$LEADER_ID]} should be dead"
curl -s http://localhost:$HTTP_PORT/get-states
echo $'\n'

wait


#### =========================================== ####
#### (#8) Sending 1 Client Request in foreground ####
#### =========================================== ####
NUMBER_REQUESTS=1
echo $'\n'
echo "============================="
echo "Sending 1 More Client Request" $(date +"%H:%M:%S")
echo "============================="
java -cp target/classes:. edu.yu.cs.com3800.stage5.Client "$NUMBER_REQUESTS" "$HTTP_PORT" "-v"
echo $'\n'


#### ================================================================================= ####
#### (#9) List paths to the files containing the Gossip Messages Received by each node ####
#### ================================================================================= ####
echo "Paths to files containing gossip messages received by each server"
for i in {0..7} ; do
    if pgrep -f "ZookeeperRunner ${udp_ports[$i]} $i" > /dev/null; then
      echo $(curl -s http://localhost:$((${udp_ports[$i]} + 1))/gossip-log-file)
    fi
done


#### =================================== ####
#### (#10) Shutdown all Server processes ####
#### =================================== ####
kill -9 `jps | grep "ZookeeperRunner" | cut -d " " -f 1`

echo $'\n'
echo "= = = = = = = = = = = = = = = ="
echo "Cleaning Class Files: mvn clean" ### Maven Cleaning Up .class Files
echo "= = = = = = = = = = = = = = = ="
echo " "
mvn -Dstyle.color=never clean

echo " "
echo "= = = = = = = = = = = = = ="
echo "Finished Stage5 Demo Script"
echo "= = = = = = = = = = = = = =" $'\n'
date +"%H:%M:%S"
echo " "
