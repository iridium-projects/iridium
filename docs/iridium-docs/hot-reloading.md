# Hot Reloading

`iridium-hot-reloading` is a Java agent that reloads already-loaded classes from compiled bytecode while the application runs. It watches a directory of `.class` files, redefines changed classes with `Instrumentation.redefineClasses`, and rebuilds the generated wiring when a registrar or validator changes. Application code does not call into this module; you attach the agent.

## Setup

Build the agent jar and attach it with `-javaagent`. The jar manifest sets `Premain-Class` and `Agent-Class` to `cc.asylum.iridium.reloading.agent.HotReloadingAgent` and `Can-Redefine-Classes: true`.

```groovy
dependencies {
    runtimeOnly project(':iridium-hot-reloading')
}

tasks.named('run') {
    def agent = project(':iridium-hot-reloading').tasks.named('jar')
    dependsOn agent
    jvmArgs "-javaagent:${agent.get().archiveFile.get().asFile.absolutePath}"
}
```

With the agent attached, rebuild to apply changes:

```bash
./gradlew build
```

No process restart is required for changes the JVM can redefine.

## Agent entry points

`HotReloadingAgent` exposes `premain(args, instrumentation)` for startup attach and `agentmain(args, instrumentation)` for attach to a running JVM. Both call the same `start` logic:

- the agent argument is the directory to watch; blank or absent defaults to `build/classes/java/main`;
- the path is made absolute and normalized;
- a daemon platform thread named `hot-reload-watcher` runs a `ClassWatcher`;
- the agent logs `watching <dir>`.

Attach does not fail when the directory is missing: the watcher sleeps 200 ms and retries until it appears, so the first compile can finish after startup.

## What a change does

`ClassWatcher` walks the watched tree, registers every directory with the WatchService for create, modify and delete events, and processes matching `.class` files. Deleted files are ignored. For each candidate it waits briefly (50 ms) to let the write settle, maps the file path to a binary name, and skips it when the last-modified time is unchanged.

`Reloader.reload(classFile, binaryName)`:

1. loads the class with `Class.forName(binaryName)`;
2. reads the bytes and calls `Instrumentation.redefineClasses`;
3. if the class's simple name ends with `RegistrarGenerated` or `Validator`, calls `WebServer.reload()`.

A successful redefinition logs `reloading class <name>`. A successful rebind logs `rebound generated wiring`.

`WebServer.reload()` is what makes generated code take effect: it reinitializes the bean pool, resets and reinitializes validation, and registers routes again. Redefining a registrar class alone is not enough, because the pool is built during startup.

## Errors

| Situation | Behaviour |
|---|---|
| `ClassNotFoundException` (class was never loaded) | Ignored; the agent does not define new classes. |
| `UnsupportedOperationException` / `UnmodifiableClassException` | Logged as `skipped redefine`; the watcher keeps running. |
| Rebind failure | Propagated as `failed to rebind generated wiring`. |
| Other reload failure | Logged against the class file; the watcher keeps running. |
| WatchService failure | Logged as `class watcher failed`. |

## Limitations

- It watches compiled `.class` files, not `src/`. You still have to compile.
- It does not define classes that were never loaded, and it does not load a class just because a file appeared.
- It cannot apply a schema change the JVM refuses to redefine (for example added methods or changed signatures); those are skipped, not retried with a restart.
- It does not restart the web server listener, and it does not reload configuration (`application.yml` is read once).
- It does not see classes outside the watched directory. Tests, or a build that emits classes elsewhere, need the agent argument changed.

## Classes

| Type | Role |
|---|---|
| `HotReloadingAgent` | Agent entry points; starts the watcher thread. |
| `ClassWatcher` | Watches the directory tree and triggers reloads (`Runnable`). |
| `Reloader` | Reads class bytes, redefines classes, and rebinds generated wiring. |

## See also

- [Getting started](getting-started.md)
- [Configuration](core/configuration.md)
- [Gradle plugin](gradle-plugin.md)
- [Web server](web/webserver.md)
- [Reference: modules](reference/modules.md)
