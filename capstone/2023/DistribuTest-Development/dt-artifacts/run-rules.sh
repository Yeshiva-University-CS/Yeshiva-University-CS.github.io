#!/bin/bash
# Enable routing
echo "running script - echo server"

PROXY_NAME=$(echo $PROXY)
OUTPUT=$(nslookup $(echo $PROXY_NAME) | awk '/^Address: / { print $2 }')
REDIRECT_PORTS=$(echo $PORTS)

echo "Proxy name is $PROXY_NAME"
echo "Proxy is located at $OUTPUT"
echo "Ports to redirect $REDIRECT_PORTS"

IFS=';' #setting space as delimiter  
read -ra ADDR <<<"$REDIRECT_PORTS" #reading str as an array as tokens separated by IFS  
for i in "${ADDR[@]}"; #accessing each element of array  
do  
	TO_PORT=9000 
	IFS='/'
	read -ra PORT <<<"$i"
	PORT_I="${PORT[0]}"
	# PROTOCOL="${PORT[1]}"
	PROTOCOL=$(echo "${PORT[1]}" | tr '[:upper:]' '[:lower:]')

	if [ "$PROTOCOL" == "udp" ]; then
	  	TO_PORT=9001
	fi

	echo "Redirecting ${PORT_I} to ${OUTPUT}:${TO_PORT}/${PROTOCOL}"

	# iptables -t nat -A OUTPUT -p "$PROTOCOL" --dport "$PORT_I" -j DNAT --to-destination "${OUTPUT}":"$TO_PORT"
	iptables-legacy -t nat -A OUTPUT -p "$PROTOCOL" --dport "$PORT_I" -j DNAT --to-destination "${OUTPUT}":"$TO_PORT"
done  

echo "Set rules"

#sleep infinity # fror testing purposes 

# run the students code
# java -jar /dt-artifacts/Test.jar node1 node2 node3