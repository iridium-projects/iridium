package io.iridium4j.bench.tasks.config;

import io.smallrye.config.ConfigMapping;
import io.smallrye.config.WithDefault;

@ConfigMapping(prefix = "tasks")
public interface TaskConfig {

  @WithDefault("100")
  int maxTasks();

  @WithDefault("MEDIUM")
  String defaultPriority();

  @WithDefault("true")
  boolean seedSampleData();
}
