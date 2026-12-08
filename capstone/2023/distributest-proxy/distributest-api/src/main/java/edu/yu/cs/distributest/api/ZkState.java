package edu.yu.cs.distributest.api;

import java.nio.ByteBuffer;

public class ZkState implements State{
    private IServerState state;

    public ZkState(IServerState state) {
        this.state = state;
    }

    public ZkState(byte[] payload) {
        this.state = getState(payload);
    }

    public enum ServerState implements IServerState {
        UNKNOWN(-1),
        LEADING(1),
        FOLLOWING(2),
        LOOKING(3),
        OBSERVING(4);
        private final int i;
        ServerState(int i) {
            this.i = i;
        }

        @Override
        public int getState() {
            return i;
        }
    }

    public IServerState getState(byte[] bytes){
        ByteBuffer buffer = ByteBuffer.wrap(bytes);
        int s = buffer.getInt();
        IServerState state;
        switch (s){
            case 1: state = ServerState.LEADING; break;
            case 2: state = ServerState.FOLLOWING; break;
            case 3: state = ServerState.LOOKING; break;
            case 4: state = ServerState.OBSERVING; break;
            default: state = ServerState.UNKNOWN;
        }
        return state;
    }

    public IServerState getState() {
        return state;
    }

    public void setState(IServerState state) {
        this.state = state;
    }
    public void setState(byte[] state) {
        this.state = getState(state);
    }


    @Override
    public byte[] getPayload() {
        ByteBuffer buffer = ByteBuffer.allocate(4);
        buffer.putInt(state.getState());
        return buffer.array();
    }

    @Override
    public String toString() {
        return ""+state;
    }
}
