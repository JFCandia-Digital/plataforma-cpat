from kafka import KafkaConsumer
import json
import time
TOPIC_NAME = "DOCUMENTS_CREATED"
KAFKA_SERVER = "kafka:9092"

kafkaUp = False

consumer = None

while not kafkaUp:
        try:
                consumer = KafkaConsumer(
                TOPIC_NAME,
                bootstrap_servers=KAFKA_SERVER,
                # to deserialize kafka.producer.object into dict
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                )
                kafkaUp = True
        except:
                print("Kafka is not up yet")
                time.sleep(1)

def showInfo(data):
        print(data)
        f = open("demo.txt", "a")
        f.write(json.dumps(data))
        f.close()

print("Consumer is running")
for data in consumer:
        email_data = data.value
        showInfo(email_data)
   