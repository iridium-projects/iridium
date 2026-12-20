package cc.asylum.bench.tasks;

import cc.asylum.bench.tasks.config.TaskConfig;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.scheduling.annotation.EnableAsync;

@SpringBootApplication
@EnableAsync
@EnableConfigurationProperties(TaskConfig.class)
public class SpringBootTasksApplication {

  public static void main(final String[] args) {
    SpringApplication.run(SpringBootTasksApplication.class, args);
  }
}
