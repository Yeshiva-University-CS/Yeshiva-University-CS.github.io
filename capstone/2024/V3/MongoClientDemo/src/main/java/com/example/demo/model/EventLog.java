package com.example.demo.model;

public class EventLog {
    private String eventName; // Name of the event
    private String eventType; // Type of event

    public EventLog(String eventName, String eventType) {
        this.eventName = eventName;
        this.eventType = eventType;
    }

    public String getEventName() {
        return eventName;
    }

    public void setEventName(String eventName) {
        this.eventName = eventName;
    }

    public void setEventType(String eventType) {
        this.eventType = eventType;
    }

    public String getEventType() {
        return eventType;
    }
// Getters and Setters
}
