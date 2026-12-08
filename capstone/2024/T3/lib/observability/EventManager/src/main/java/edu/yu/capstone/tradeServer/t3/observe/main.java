package edu.yu.capstone.tradeServer.t3.observe;

import java.io.IOException;


public class main {
    public static void main(String[] args) {

        String operationConfigJson = "{ \"1\": {\"operations\": { \"duration\": { \"operationType\": \"PLUS\", \"keys\": [\"startTime\", \"endTime\"], \"resultKey\": \"totalDuration\" }, \"sensorCalculation\": { \"operationType\": \"PLUS\", \"keys\": [\"sensorA_TIMES_sensorB\", \"sensorC\"], \"resultKey\": \"sensorValue\" } } } }";

        try {
            EventProcessor eventProcessor = new EventProcessor(operationConfigJson);

            String event1Json = "{ \"poolId\": 1, \"eventID\": 1, \"eventType\": \"duration\", \"data\": { \"startTime\": 100} }";
            eventProcessor.processEvent(event1Json);

            String event2Json = "{ \"poolId\": 1, \"eventID\": 1, \"eventType\": \"duration\", \"data\": { \"endTime\": 200} }";
            eventProcessor.processEvent(event2Json);

            String event3Json = "{ \"poolId\": 1, \"eventID\": 2, \"eventType\": \"sensorCalculation\", \"data\": { \"sensorA_TIMES_sensorB\": 100} }";
            eventProcessor.processEvent(event3Json);
        } catch (IOException e) {
            e.printStackTrace();
        }
    }
}
//! ADD ID NODES
//! ADD PID 
//eventID should be something thats diff and add actionID
//Use Kaffka Streams to store events?

