rootProject.name = "iridium-workspace"

includeBuild("core/iridium-gradle")
includeBuild("core/forgery")
includeBuild("core/iridium-framework")
includeBuild("core/iridium-devtools")

includeBuild("components/iridium-web-undertow")
includeBuild("components/iridium-json-avaje")
includeBuild("components/iridium-xml-jackson")
includeBuild("components/iridium-websocket-netty")

includeBuild("extensions/iridium-actuator")
includeBuild("extensions/iridium-openapi")

includeBuild("demos/iridium-demo-hello")
includeBuild("demos/iridium-demo-tasks")
