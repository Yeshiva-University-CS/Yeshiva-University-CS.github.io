import { Kafka } from "kafkajs";
import EventManager from './EventManager.js'
const kafka = new Kafka({
    clientId: "observability-demo",
    brokers: [process.env.KAFKA_URL],
});

const producer = kafka.producer();
console.log("Created producer");
await producer.connect();
console.log("Connected to producer");

const eventManager = new EventManager(producer, "machine-1");
const poolId = "testpool";


setInterval(() => {
    // This method shouldnt be invoked more than once a second
    eventManager.send1SecondCPUUsage(poolId);

    eventManager.sendMemoryUsage(poolId);

    eventManager.sendEvent(poolId, Math.floor(Math.random() * 1000000000),"testKey", Math.random() * 100);
}, 1000);