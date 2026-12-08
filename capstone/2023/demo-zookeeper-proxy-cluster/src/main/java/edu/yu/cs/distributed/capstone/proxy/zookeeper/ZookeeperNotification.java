package edu.yu.cs.distributed.capstone.proxy.zookeeper;

import edu.yu.cs.distributed.capstone.proxy.connection.notifications.Notification;
import edu.yu.cs.distributed.capstone.proxy.connection.notifications.NotificationState;

import java.nio.ByteBuffer;

/**
 * <a href="https://github.com/apache/zookeeper/blob/ee8014adc748901b642e66c5734082d50b077a84/zookeeper-server/src/main/java/org/apache/zookeeper/server/quorum/FastLeaderElection.java#L112">...</a>
 */

public class ZookeeperNotification implements Notification {
    long leader;
    String zxid;
    String peerEpoch;
    State state;

    /**
     * <a href="https://github.com/apache/zookeeper/blob/ee8014adc748901b642e66c5734082d50b077a84/zookeeper-server/src/main/java/org/apache/zookeeper/server/quorum/QuorumPeer.java">...</a>
     */
    public enum State {
        LOOKING, FOLLOWING, LEADING, OBSERVING
    }

    public ZookeeperNotification(byte[] payload) {
        ByteBuffer response = ByteBuffer.wrap(payload);
        response.clear();
        int role = response.getInt();
        System.out.println("ROLE("+role+")");
        state = getState(role);
        leader = response.getLong();
        zxid = Long.toHexString(response.getLong());
        peerEpoch = Long.toHexString(response.getLong());
    }
    @Override
    public NotificationState getNodeState() {
        if(state == State.FOLLOWING)
            return NotificationState.FOLLOWING;
        else if(state == State.OBSERVING)
            return NotificationState.OBSERVING;
        else if(state == State.LEADING)
            return NotificationState.LEADING;
        else
            return NotificationState.LOOKING;
    }

    private State getState(int role){
        switch (role) {
            case 0:
                return State.LOOKING;
            case 1:
                return State.FOLLOWING;
            case 2:
                return State.LEADING;
            default:
                return State.OBSERVING;
        }
    }

    @Override
    public String toString() {
        return "ZookeeperNotification{" +
                "leader=" + leader +
                ", zxid=" + zxid +
                ", state=" + state +
                ", peerEpoch=" + peerEpoch +
                '}';
    }
}
