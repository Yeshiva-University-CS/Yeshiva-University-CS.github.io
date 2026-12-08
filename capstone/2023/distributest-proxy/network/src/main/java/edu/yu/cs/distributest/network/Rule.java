package edu.yu.cs.distributest.network;

import java.io.File;
import java.io.IOException;
import java.util.StringJoiner;

public class Rule {
    private final StringJoiner command;

    public Rule() {
        this.command = new StringJoiner(" ", "iptables ", "");
    }

    public void onTable(Table table){
        command.add("-t");
        command.add(table.toString());
    }

    public void withOption(Option option){
        command.add(option.toString());
    }

    public void onChain(Chain chain){
        command.add(chain.toString());
    }

    public void fromPort(PortDirection direction, String port){
        command.add(direction.toString());
        command.add(port);
    }

    public void toDestination(String destination){
        command.add("--to-destination");
        command.add(destination);
    }

    public void withJump(Target target){
        command.add(Option.JUMP.toString());
        command.add(target.toString());
    }

    public void usingProtocol(Protocol protocol){
        command.add(Option.PROTOCOL.toString());
        command.add(protocol.toString());
    }

    public void withTarget(Target target){
        command.add(target.toString());
    }

    public String getCommand(){
        return command.toString();
    }

    public void apply() throws IOException {
        ProcessBuilder pb = new ProcessBuilder(command.toString());
        pb.inheritIO();
        pb.command("/bin/bash -c ./run-rules.sh");
        pb.start();
    }
}
