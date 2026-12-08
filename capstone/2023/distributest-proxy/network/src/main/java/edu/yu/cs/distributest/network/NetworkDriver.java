package edu.yu.cs.distributest.network;

import java.io.IOException;

public class NetworkDriver {
    public static void main(String[]args) throws IOException {
        System.out.println(args[0]);
        Rule rule = new Rule();
        rule.onTable(Table.NAT);
        rule.withOption(Option.APPEND);
        rule.onChain(Chain.PREROUTING);
        rule.usingProtocol(Protocol.TCP);
        rule.fromPort(PortDirection.INCOMING, "9000");
        rule.withJump(Target.DNAT);
        rule.toDestination(args[0]+":9000");
        rule.apply();

        Rule rule2 = new Rule();
        rule2.onTable(Table.NAT);
        rule2.withOption(Option.APPEND);
        rule2.onChain(Chain.POSTROUTING);
        rule2.withJump(Target.MASQUERADE);
        rule2.apply();
    }
}
