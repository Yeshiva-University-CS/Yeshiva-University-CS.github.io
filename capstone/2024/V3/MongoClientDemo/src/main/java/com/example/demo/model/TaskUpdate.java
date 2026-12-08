package com.example.demo.model;

import lombok.Data;
import lombok.NoArgsConstructor;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;

@Data
@NoArgsConstructor  // Add this annotation to generate a default constructor
@Document(collection = "tasks")
public class TaskUpdate {
    //int taskId, EventType eventType, EventName eventName, TaskStatus status, Integer requeueNum

    @Id
    private String taskId = "";
    private EventType eventType;
    private EventName eventName;
    private TaskStatus status;
    private Integer requeueNum = -1;

    public TaskUpdate(String taskId, EventType eventType, EventName eventName, TaskStatus status, Integer requeueNum) {
        this.taskId = taskId;
        this.eventType = eventType;
        this.eventName = eventName;
        this.status = status;
        this.requeueNum = requeueNum;
    }

    public String getTaskId() {
        return taskId;
    }

    public EventType getEventType() {
        return eventType;
    }

    public EventName getEventName() {
        return eventName;
    }

    public TaskStatus getStatus() {
        return status;
    }

    public Integer getRequeueNum() {
        return requeueNum;
    }

    public void setTaskId(String taskId) {
        this.taskId = taskId;
    }

    @Override
    public String toString() {
        return "TaskUpdate{" +
                "taskId='" + taskId + '\'' +
                ", eventType=" + eventType +
                ", eventName=" + eventName +
                ", status=" + status +
                ", requeueNum=" + requeueNum +
                '}';
    }

    public void setEventType(EventType eventType) {
        this.eventType = eventType;
    }

    public void setEventName(EventName eventName) {
        this.eventName = eventName;
    }

    public void setStatus(TaskStatus status) {
        this.status = status;
    }

    public void setRequeueNum(Integer requeueNum) {
        this.requeueNum = requeueNum;
    }
}
