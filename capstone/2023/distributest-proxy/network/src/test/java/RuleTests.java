import edu.yu.cs.distributest.network.*;
import org.junit.Assert;
import org.junit.Test;

public class RuleTests {
    @Test
    public void PreRoutingTest(){
        Rule rule = new Rule();
        rule.onTable(Table.NAT);
        rule.withOption(Option.APPEND);
        rule.onChain(Chain.PREROUTING);
        rule.usingProtocol(Protocol.TCP);
        rule.fromPort(PortDirection.INCOMING, "9000");
        rule.withJump(Target.DNAT);
        rule.toDestination("127.0.0.1:9000");

        String expected = "iptables -t nat -A PREROUTING -p tcp --dport 9000 -j DNAT --to-destination 127.0.0.1:9000";
        Assert.assertEquals(expected, rule.getCommand());

        Rule rule2 = new Rule();
        rule2.onTable(Table.NAT);
        rule2.withOption(Option.APPEND);
        rule2.onChain(Chain.POSTROUTING);
        rule2.withJump(Target.MASQUERADE);

        String expected2 = "iptables -t nat -A POSTROUTING -j MASQUERADE";
        Assert.assertEquals(expected2, rule2.getCommand());
    }
}
