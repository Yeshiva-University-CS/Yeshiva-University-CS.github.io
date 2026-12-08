# demo-java-server-proxy

### Step 1

run ```mvn clean install``` on both the ```java-server``` and the ```java-server-proxy``` to generate ```.jar``` files


### Step 2
```
docker-compose.yml build
```

```
docker-compose.yml up
```

### Step 3

Go to the proxy server ```http://localhost:8080```


## Architecture

### Overview 

<p align="center">
  <img src="/img/proxy-cluster.png" width="500" />
</p>


### Demo Focus

<p align="center">
  <img src="/img/zoom-in.jpeg" width="500" />
</p>
