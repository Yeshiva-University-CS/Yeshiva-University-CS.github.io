package yu.cs.capstone.v1.DataRouter;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.scheduling.annotation.EnableAsync;

@EnableAsync
@EnableJpaRepositories(basePackages = "yu.cs.capstone.v1.DataRouter.repository")
@SpringBootApplication(scanBasePackages = "yu.cs.capstone.v1.DataRouter")
public class S3API extends Thread {

    @Override
    public void run() {
        SpringApplication.run(S3API.class);
    }


    public static void main(String[] args) {
        S3API s3API = new S3API();
        s3API.start();
    }
}