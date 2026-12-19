tasks.register("testAll") {
    group = "verification"
    description = "Runs tests across all included Iridium builds."
    dependsOn(
        gradle.includedBuilds
            .filter { it.name !in setOf("iridium-web-undertow") }
            .map { it.task(":test") },
    )
}

tasks.register("publishAllToMavenLocal") {
    group = "publishing"
    description = "Publishes all library/plugin builds to Maven Local."
    dependsOn(
        gradle.includedBuilds
            .filter { !it.name.startsWith("iridium-demo-") }
            .map { it.task(":publishToMavenLocal") },
    )
}
