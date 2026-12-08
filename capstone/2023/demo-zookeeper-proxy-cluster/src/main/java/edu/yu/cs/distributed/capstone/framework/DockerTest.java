package edu.yu.cs.distributed.capstone.framework;

import com.github.dockerjava.api.model.*;
import com.github.dockerjava.core.DockerClientConfig;
import com.github.dockerjava.core.DockerClientImpl;
import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.api.command.BuildImageCmd;
import com.github.dockerjava.api.command.BuildImageResultCallback;
import com.github.dockerjava.api.command.CreateContainerResponse;
import com.github.dockerjava.api.command.InspectContainerResponse;
import com.github.dockerjava.api.command.InspectImageCmd;
import com.github.dockerjava.api.command.InspectImageResponse;
import com.github.dockerjava.api.command.PullImageResultCallback;
import com.github.dockerjava.core.DefaultDockerClientConfig;
import com.github.dockerjava.httpclient5.ApacheDockerHttpClient;
import com.github.dockerjava.transport.DockerHttpClient;
import com.github.dockerjava.transport.DockerHttpClient.Request;
import com.github.dockerjava.transport.DockerHttpClient.Response;

import java.io.File;
import java.io.IOException;
import java.time.Duration;
import java.util.List;

public class DockerTest {

    private static final String DOCKER_BASE_IMAGE = "amazoncorretto:17";

    public static void main(String[] args) {
        DockerClientConfig config = DefaultDockerClientConfig.createDefaultConfigBuilder().build();

        DockerHttpClient httpClient = new ApacheDockerHttpClient.Builder()
                .dockerHost(config.getDockerHost())
                .sslConfig(config.getSSLConfig())
                .maxConnections(100)
                .connectionTimeout(Duration.ofSeconds(30))
                .responseTimeout(Duration.ofSeconds(45))
                .build();

        Request request = Request.builder()
                .method(Request.Method.GET)
                .path("/_ping")
                .build();

        try (Response response = httpClient.execute(request)) {
            System.out.println(response);
            assert (response.getStatusCode() == 200);
            assert (new String(response.getBody().readAllBytes()).equals("OK"));
            // assertThat(IOUtils.toString(response.getBody()), equals("OK"));
        } catch (IOException e) {
            e.printStackTrace();
            return;
        }

        DockerClient dockerClient = DockerClientImpl.getInstance(config, httpClient);
        File dockerFile = new File("./dockerfile");
        String image = buildImage(dockerClient, dockerFile);
        CreateContainerResponse container = startContainer(dockerClient, image);
        InspectContainerResponse inspectResponse = dockerClient.inspectContainerCmd(container.getId()).exec();
        NetworkSettings ns = inspectResponse.getNetworkSettings();
        System.out.println(ns);

    }

    public static CreateContainerResponse startContainer(DockerClient dockerClient, String imageName) {
        HostConfig config = HostConfig.newHostConfig()
                .withNetworkMode("bridge")
                .withPortBindings(
                        new PortBinding(
                            Ports.Binding.bindIpAndPort("0.0.0.0", 9000),
                            new ExposedPort(9000)
                        )
                );
        CreateContainerResponse container = dockerClient.createContainerCmd(imageName)
                .withExposedPorts(List.of(new ExposedPort(9000)))
                .withHostConfig(config)
                .exec();
        dockerClient.startContainerCmd(container.getId()).exec();
        return container;
    }

    public static String buildImage(DockerClient dockerClient, File dockerFile) {
        String imageId = dockerClient.buildImageCmd(dockerFile).exec(new BuildImageResultCallback()).awaitImageId();
        return imageId;
    }

    public static void buildJar() {

    }

    public static void pullImage(DockerClient dockerClient, String imageName) {
        PullImageResultCallback callback = new PullImageResultCallback();
        dockerClient.pullImageCmd(imageName).exec(callback);
        try {
            callback.awaitCompletion();
        } catch (InterruptedException e) {
            throw new IllegalStateException("Failed to pull image: " + imageName);
        }
    }
}
