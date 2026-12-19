# Events

Iridium events are plain objects. You mark the event type with `@Event` and a handler method with `@Subscribe`; the processor writes an `EventDefinition` and registers it on `EventBus`. Publishing does not scan for listeners.

## Declaring events and subscribers

```java
@Event
public record OrderPlaced(String id, int quantity) {
}

@Component
public final class Audit {
  @Subscribe
  public void onOrderPlaced(final OrderPlaced event) {
    // runs on an iridium-event-N worker, or on the shutdown thread during drain
  }
}
```

`@Event` (`cc.asylum.iridium.event.Event`) is a type annotation with no members and `CLASS` retention. `@Subscribe` (`cc.asylum.iridium.event.Subscribe`) is a method annotation with no members and `CLASS` retention.

The handler annotation is `@Subscribe`, not `@EventHandler`. `EventHandler<E>` is the functional interface (`void run(E event)`) that a generated definition stores; it is not an annotation.

`EventContributor` rejects a `@Subscribe` method unless all of these hold:

| Rule | Compile error |
| --- | --- |
| Declared on a type that carries `@Register` | `@Subscribe methods must be declared on a @Register type` |
| That type's bean name is already claimed | `no bean registered for '<decapitalized simple name>'` |
| `public` and not `static` | `@Subscribe methods must be public instance methods` |
| Returns `void` | `@Subscribe methods must return void` |
| Takes exactly one parameter | `@Subscribe methods must take exactly one parameter` |
| Parameter is not a primitive | `@Subscribe methods must take an object` |
| Parameter type carries `@Event` | `@Subscribe methods must take an @Event type` |

The processor reads `@Event` from the parameter's declared type; it does not walk supertypes. A subclass of an event type is not a match.

## Generated definitions and registration

Methods for the same event type share one definition. The generated nested class is named `<EventSimpleName>Definition` and implements `EventDefinition<E>`. It provides `id()`, `type()`, and `handlers()`. Each handler is a lambda that loads the owning bean from the pool and calls the method.

Registration is a line in the generated registrar, not a bean name:

```java
pool.get(EventBus.class).register(new OrderPlacedDefinition(pool));
```

`EventDefinition.dispatch(event)` calls `handler.run(event)` for each handler in array order and does not catch exceptions.

`EventBus` (`cc.asylum.iridium.event.EventBus`) is a `@Component`, but `EventBusContributor` creates it only when the round contains any `@Subscribe` method and the name `eventBus` is not already claimed. That contributor runs before ordinary components, so the bus exists when subscriber beans are constructed. If no `@Subscribe` method is present, there is no `EventBus` bean.

## Publishing

```java
@Component
public final class Orders {
  private final EventBus events;

  public Orders(final EventBus events) {
    this.events = events;
  }

  public void place(final String id, final int quantity) {
    final Result<Unit, Exception> published = events.publish(new OrderPlaced(id, quantity));
    published.ifErr(error -> log.warn("Event was not queued: {}", error));
  }
}
```

`EventBus` exposes two publish methods:

```java
Result<Unit, Exception> publish(Object event)
<E> Result<Unit, QueueOverflowException> publish(EventDefinition<E> definition, E event)
```

`publish(Object)` looks up the definition with `event.getClass()`. The lookup is exact and does not match a supertype.

| Case | Result |
| --- | --- |
| `null` event | `Err` of `NullPointerException` with message `event` |
| No definition for the exact runtime class | `Err` of `UnknownEventException` |
| The target lane accepts the event | `Ok` of `Unit.INSTANCE` |
| The lane is full, or the bus is stopped | `Err` of `QueueOverflowException` |

`publish(EventDefinition, event)` does not check for null and does not look up the class; it only offers the pair to a lane. Its error type is `QueueOverflowException`.

Both `UnknownEventException` and `QueueOverflowException` extend `RuntimeException` and override `fillInStackTrace` to return `this`.

## Lanes, workers, and backpressure

`EventBus` uses four fixed lanes. A publishing thread claims one lane per bus in a `ThreadLocal` and reuses it for later publishes.

Each lane is a bounded `EventLane` ring buffer. Its capacity comes from `iridium.event.queueSlots`:

| Key | Default | Meaning |
| --- | --- | --- |
| `iridium.event.queueSlots` | `4096` | Slots per lane. Must be at least 2 and a power of two, or construction throws `IllegalArgumentException` with `queueSlots must be a power of two`. |
| `iridium.event.workers` | `0` | Worker thread count. A value below 1 means `Runtime.getRuntime().availableProcessors()`. |

The keys are injected through the constructor with `@Value`. Lane count is not configurable; it is always 4. `EventWorker` runs each worker thread, polling its lane into an `EventDelivery` and dispatching there. Worker threads are daemon threads named `iridium-event-<i>`. Worker `i` polls lane `i & 3`, so with more than four workers, several workers share a lane.

Publishing is non-blocking. When a lane has no free slot, `offer` fails and `publish` returns the `QueueOverflowException` result. The caller decides whether to retry or drop the event. The same result is returned after the bus has stopped.

## Delivery semantics and failures

- Delivery is in-process and best-effort. An accepted event is dispatched unless the process dies before the bus stops and drains.
- Each lane is FIFO, but there is no ordering guarantee across lanes.
- Within one event type, handlers run in the order the processor found them. There is no per-handler priority annotation.
- A `RuntimeException` thrown by a handler is caught and ignored on the worker thread. It does not change the already-returned `publish` result. Other `Throwable` types are not caught by the worker.
- During shutdown, `EventBus.stop()` dispatches leftover events directly on the shutdown thread. An exception there is not wrapped by the worker's catch.

## Shutdown

`EventBus.stop()` is annotated with `@OnShutdown` (default priority `0`). It sets `running` to false, stops and joins the workers, then drains every lane on the shutdown thread. A publish after that point takes the overflow path and does not enqueue. See [Shutdown](shutdown.md).

## See also

- [Dependency injection](dependency-injection.md)
- [Configuration](configuration.md)
- [Result](result.md)
- [Shutdown](shutdown.md)
- [Architecture](../architecture.md)
