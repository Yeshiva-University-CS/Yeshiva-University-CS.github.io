# clientHTTPRequestRouter

Create docker network (assuming not using docker-compose):
- docker network create mynet

Commands to run:
- Rabbitmq:
    - docker run -d --name rabbitmq --network mynetwork -p 5672:5672 -p 15672:15672 rabbitmq:management
    - In order to view dashboard, go to http://localhost:15672/#/
        - User: guest
        - Pass: guest
- api-gateway:
    - docker build -t api-gateway .
    - docker run -d --name api-gateway --network mynetwork -p 8000:8000 api-gateway
- Service1 (replace service number for other services):
    - docker build -t service1 .
    - docker run -d --name service1 --network mynetwork service1
- API Call to Test service1 (replace service number to test other services):
    - curl -X POST "http://localhost:8000/api/user/request/service1" -H "Content-Type: application/json" -d '{"message": "Hello, Service1"}'