FROM ubuntu
RUN apt-get update
RUN apt-get install -y iptables
RUN apt-get install -y default-jdk
RUN apt-get install -y netcat
RUN apt install -y curl
RUN apt install -y net-tools
RUN apt install -y dnsutils
ADD ./target/echo-server-1.0-jar-with-dependencies.jar node.jar
COPY ./run-rules.sh run-rules.sh
RUN chmod +x ./run-rules.sh