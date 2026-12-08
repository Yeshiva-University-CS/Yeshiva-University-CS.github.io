#!/bin/bash
# Enable routing
echo "running script - echo server"

OUTPUT=$(nslookup proxy | awk '/^Address: / { print $2 }')
echo "${OUTPUT}"

# Redirect all incoming traffic before any routing decision is made
#iptables -t nat -A PREROUTING -p tcp --dport 2181 -j REDIRECT --to-port 9090
#iptables -t nat -A PREROUTING -p tcp --dport 2888 -j REDIRECT --to-port 9090
#iptables -t nat -A PREROUTING -p tcp --dport 3888 -j REDIRECT --to-port 9090

#iptables -t nat -A PREROUTING -p tcp --dport 9000 -j REDIRECT --to-port 9090

# SEEMS LIKE OUTGOING MESSAGES
iptables -t nat -A OUTPUT -p tcp --dport 9000 -j DNAT --to-destination "${OUTPUT}":9090


#iptables -t nat -A OUTPUT -p tcp --dport -j DNAT --to 127.0.0.1:9090


echo "Set rules"
#java -jar /tcp-node.jar &
#sleep 10s
#java -DsocksProxyHost=0.0.0.0 -DsocksProxyPort=9090 -jar /node.jar
java -jar /node.jar