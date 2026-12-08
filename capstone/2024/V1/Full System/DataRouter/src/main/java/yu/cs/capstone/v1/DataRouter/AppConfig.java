package yu.cs.capstone.v1.DataRouter;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import yu.cs.capstone.v1.ServerRing;

@Configuration
public class AppConfig {

    @Bean
    public ServerRing serverRing() {
        return new ServerRing();
    }

}