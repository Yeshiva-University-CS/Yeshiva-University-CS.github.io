package edu.yu.cs.distributest.tcp;

public enum NotificationState {
    LOOKING("LOOKING"),
    FOLLOWING("FOLLOWING"),
    LEADING("LEADING"),
    OBSERVING("OBSERVING");

    NotificationState(String state) {
        this.state = state;
    }

    private String state;
}