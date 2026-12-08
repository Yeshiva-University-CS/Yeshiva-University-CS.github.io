class MockKafkaProducer():

    def __init__(self, filename) -> None:
        self.file = open(filename, "w+")

    def send(self, topic, value):
        print("Publishing to: "+ str(topic))
        print("----Mesage----")
        print(value)
        print("-----End-----")

