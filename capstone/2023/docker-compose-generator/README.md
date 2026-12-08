# Docker-Compose Generator

The Docker Compose Generator is a Java-based tool that generates Docker Compose YAML files based on a set of services and networks specified in Java code.

[//]: # (### Prerequisites)

[//]: # ()
[//]: # (To use the Docker Compose Generator, you must have the following software installed on your system:)

[//]: # ()
[//]: # (* Java 11)

[//]: # (* Apache Maven)

## Usage

To use the Docker Compose Generator, you need to define the services and networks that you want to include in the Docker Compose YAML file.

### Defining Docker Services
To define a service, create a new instance of the DockerService class and set its properties. For example:

```
DockerService service = new DockerService("service-name");
service.setImage("zookeeper")
    .setHost("my-service")
    .setContainerName("my-container-name")
    .addPorts(List.of("9000:9000", "9099:9099"))
    .addEnvironmentVariables(Map.of("MY_ID", "1", "HOST", "0.0.0.0"))
    .addDependency("my-service2");
    .addNetwork(dockerNet)
```
- You can also set environment variables, volumes, and other properties using the methods provided by the DockerService class.

### Defining Docker Networks
To define a network, create a new instance of the DockerNetwork class and set its properties. For example:

```
DockerNetwork dockerNet = new DockerNetwork("my-net");
dockerNet.setDriver("host");
```
You can also set other properties using the methods provided by the DockerNetwork class.

### Generating the docker-compose.yml file
To generate the Docker Compose YAML file, create a new instance of the DockerComposeGenerator class and add your services and networks to it. For example:

```
new DockerComposeGenerator()
    .setVersion("3.1")
    .addService("proxy", service);
    .addNetwork("my-network", network);
    .generate();
```
This will generate a docker-compose.yml file.
