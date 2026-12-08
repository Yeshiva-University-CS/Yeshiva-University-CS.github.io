import EventManager from "./EventManager.js"
import os from "os";

export default class MockKafkaProducer {
    constructor() {

    }

    send({ topic, messages }) {
        console.log("Publishing to: ", topic)
        console.log("----Mesage----")
        console.log(messages)
        console.log("-----End-----")
    }
}


function exampleUsage() {
    const mockKafka = new MockKafkaProducer()
    const eventManager = new EventManager(mockKafka, "machine-1");
    const poolId = "test-pool"

    setInterval(() => {
        // This method shouldnt be invoked more than once a second
        eventManager.send1SecondCPUUsage(poolId);
        
        eventManager.sendMemoryUsage(poolId);
        
        eventManager.sendEvent(poolId, {
            eventId: 1,
            eventKey: "testKey",
            eventValue: "testValue"
        });

    }, 1000)
}


exampleUsage()