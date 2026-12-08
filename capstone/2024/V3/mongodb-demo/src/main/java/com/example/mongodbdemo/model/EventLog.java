package com.example.mongodbdemo.model;

public class EventLog {
    public String eventName; // Name of the event
    public String eventType; // Type of event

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
