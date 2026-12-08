package simpleclusterjar;


public enum CustomEnum  {
    TCP(1),
    UDP(2);

    final int state;

    CustomEnum(int state) {
        this.state = state;
    }

    public int getState() {
        return this.state;
    }
}