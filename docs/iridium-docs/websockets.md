# WebSockets

The `iridium-ws` module provides a transport-independent WebSocket runtime: annotated controllers, a router that decodes and dispatches frames, JSON and XML codecs selected by subprotocol, and pluggable client and server transports. Client and server implementations are discovered with `ServiceLoader`, so the framework does not open a socket by itself.

## Controller annotations

| Annotation | Target | Package | Purpose |
|---|---|---|---|
| `@WSController` | type | `cc.asylum.iridium` | Marks the controller and sets its endpoint path (`value`). |
| `@OnOpen` | method | `cc.asylum.iridium.annotation` | Invoked when a connection opens. |
| `@OnMessage` | method or parameter | `cc.asylum.iridium.annotation` | Handles an inbound message; `value` names the message type. |
| `@OnClose` | method | `cc.asylum.iridium.annotation` | Invoked when a connection closes. |
| `@OnError` | method | `cc.asylum.iridium.annotation` | Invoked when a connection reports an error. |
| `@SendTo` | method | `cc.asylum.iridium.annotation` | Routes the returned value to a named endpoint instead of the current session. |
| `@Message` | type | `cc.asylum.iridium` | Optional wire name for a message type. |

`@WSController` is itself `@Register`, so the controller class (or a concrete implementation of an annotated interface) becomes a bean.

## Writing a controller

```java
package app;

import cc.asylum.iridium.WSController;
import cc.asylum.iridium.annotation.OnClose;
import cc.asylum.iridium.annotation.OnError;
import cc.asylum.iridium.annotation.OnMessage;
import cc.asylum.iridium.annotation.OnOpen;
import cc.asylum.iridium.annotation.SendTo;
import cc.asylum.iridium.session.WebSocketSession;

@WSController("/chat")
public final class ChatController {

  @OnOpen
  public void open(final WebSocketSession session) {
    session.attributes().put("joined", true);
  }

  @OnMessage(Hello.class)
  public Reply hello(final Hello message, final WebSocketSession session) {
    return new Reply("hello " + message.text());
  }

  @OnMessage(Hello.class)
  @SendTo("/chat")
  public Reply broadcast(final Hello message) {
    return new Reply(message.text());
  }

  @OnClose
  public void close(final WebSocketSession session, final int status, final String reason) {
  }

  @OnError
  public void error(final WebSocketSession session, final Throwable error) {
  }
}
```

Method rules enforced by the processor:

- `@OnOpen` parameters may only be a `WebSocketSession`. A non-void return is sent to the new connection.
- `@OnClose` parameters may be a `WebSocketSession`, an `int`/`Integer`/`long`/`Long` status, or a `String` reason.
- `@OnError` parameters may be a `WebSocketSession` or a `Throwable`.
- `@OnMessage` parameters may be a `WebSocketSession` and the message type. Declare the type with `@OnMessage(Hello.class)` on the method, or put `@OnMessage(Hello.class)` on the message parameter and leave the method annotation bare. A non-void return is sent to the current session, or broadcast when `@SendTo` names a path.

## Router and endpoints

`WebSocketRouter` is the transport-independent dispatcher and implements the low-level `WebSocketHandler`. It maps a connection path to a `WebSocketEndpoint` and holds the active sessions.

```java
WebSocketRouter router = new WebSocketRouter();

router.endpoint("/chat")
    .onOpen(session -> { })
    .onMessage(Hello.class, (session, message) -> new Reply("hi"))
    .onVoidMessage(Ping.class, (session, message) -> { })
    .onClose((session, status, reason) -> { })
    .onError((session, error) -> { });

router.onOpen(session);
router.onMessage(session, text);
router.broadcast("/chat", new Reply("all"));
```

- `endpoint(path)` normalizes the path and returns the existing or new endpoint.
- `sessions()` returns an immutable snapshot of attached sessions.
- `broadcast(endpoint, message)` sends to every session on an endpoint; a blank endpoint targets all sessions.
- `WebSocketRouter.load()` builds a router from every `WebSocketRegistrar` found with `ServiceLoader`.

The annotation processor generates `WebSocketRegistrarGenerated`, which registers `@WSController` methods as endpoint handlers through `WebSocketRegistrar`. The registrar is discovered at startup; you do not register controllers manually.

## Message framing

Every text frame is a header line followed by the payload:

```text
<type>\n<payload>
```

`WebSocketFrame` encodes and decodes this form. The type is the message's wire name: the `@Message` value when present, otherwise the fully qualified class name (`MessageNames.of`). A blank type or a type containing a line break is rejected.

The router decodes the frame, looks up the route by type, decodes the payload with the session codec, validates the message with the validation runtime, then invokes the handler.

## Codecs and subprotocols

`WebSocketCodec` encodes and decodes payloads for one subprotocol id:

```java
public interface WebSocketCodec {
  String id();
  Result<String, Exception> encode(Object message);
  <T> Result<T, Exception> decode(String payload, Class<T> type);
}
```

`WebSocketCodecs` is an immutable registry. It always contains the built-in `json` and `xml` codecs and adds any `WebSocketCodec` found with `ServiceLoader`. Selection rules:

- No or blank negotiated protocol selects `json` (`WebSocketCodecs.DEFAULT`).
- A leading `iridium.` prefix is stripped, so `iridium.xml` selects `xml`.
- For a comma-separated value the first entry is used.
- An unknown id throws; the router then closes the connection with policy violation.

`JsonWebSocketCodec` and `XmlWebSocketCodec` extend `MapperWebSocketCodec`, which delegates to `Serializers.json()` / `Serializers.xml()`. `WebSocketSession.codec()` selects a codec from the negotiated protocol on first use; `session.codec(myCodec)` overrides it.

## Sessions and connections

`WebSocketSession` extends `Session` and represents one conversation:

| Member | Description |
|---|---|
| `id()`, `path()`, `protocol()` | Connection identity and negotiated subprotocol. |
| `attributes()` | Thread-safe per-session attribute map. |
| `codec()` / `codec(WebSocketCodec)` | Read or override the session codec. |
| `send(Object)` | Encode under the message's wire name and send. |
| `send(String type, Object)` | Encode under an explicit wire type. |
| `sendText(String)` | Send a raw, unframed text frame. |
| `close()` / `close(status, reason)` | Close the session. |
| `NORMAL`, `POLICY_VIOLATION` | Close codes `1000` and `1008`. |

`WebSocketConnection` is the transport-level abstraction a session wraps: `id()`, `path()`, `protocol()`, `sendText(String)` and `close(int, String)`.

## Client and server SPI

Client:

```java
public interface WebSocket {
  WebSocketSession connect(String url) throws Exception;
  default WebSocketSession connect() throws Exception { return connect(null); }
  static WebSocket load(); // first ServiceLoader implementation
}
```

`WebSocketSessionFactory` implements `SessionFactory<WebSocketSession>` and connects through the discovered client, optionally to a fixed URL. A client transport must be present on the classpath for `WebSocket.load()` to succeed.

Server:

```java
public interface WebSocketServer {
  void start(int port, String host, WebSocketHandler handler);
  default void start(int port, String host) { start(port, host, WebSocketRouter.load()); }
  void stop();
  static WebSocketServer load(); // first ServiceLoader implementation
}
```

The module defines the server SPI but ships no implementation; provide one and list it in `META-INF/services/cc.asylum.iridium.ws.server.WebSocketServer`. `start(port, host)` loads the annotated router for you.

## Error handling

When a frame cannot be handled the router sends an error frame under the wire type `iridium.error`. `WebSocketError` carries `code`, `message` and constraint `violations`:

| Code | Cause |
|---|---|
| `unknown_type` | No route is registered for the frame type. |
| `invalid_message` | The codec could not decode the payload. |
| `validation_failed` | Decoded message failed validation. |

Routing and framing failures close the connection instead:

- an unknown endpoint or an unnegotiable subprotocol closes with `POLICY_VIOLATION`;
- a malformed frame closes with `POLICY_VIOLATION`;
- an error with no registered `@OnError` handler closes with `POLICY_VIOLATION`;
- an exception thrown by a handler is passed to the error handler.

## See also

- [Serialization](serialization.md)
- [Validation](validation.md)
- [Web routing](web/routing.md)
- [Reference: modules](reference/modules.md)
