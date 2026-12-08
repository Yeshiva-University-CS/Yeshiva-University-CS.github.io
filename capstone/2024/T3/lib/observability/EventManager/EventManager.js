export default class EventManager {
    constructor(kafkaProducer) {
        this.producer = kafkaProducer;
    }

    async sendEvent(poolId, msg) {
        try {
            console.log("Attemting to publish message to kafka", msg);
            await this.producer.send({
                topic: process.env.OBSERVABILITY_EVENTS_TOPIC,
                messages: [{ key: poolId, value: JSON.stringify({poolId, ...msg}) }],
            });
            console.log("Sent message successfully");
        } catch (error) {
            console.error(`Error publishing message: ${error}`);
        }
    }
}
