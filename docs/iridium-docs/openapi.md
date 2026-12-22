# OpenAPI

`iridium-openapi` documents a running application. Controller methods declare documentation with annotations; an annotation processor turns those declarations into an `OpenApiMetadataProvider`; at runtime `OpenApiController` projects the live router into an OpenAPI 3 document and serves a Swagger UI via the Views API. It is an optional extension that depends on swagger-core.

## Annotations

All annotations live in `cc.asylum.iridium.web.openapi.annotation` and have `CLASS` retention.

| Annotation | Target | Purpose |
|---|---|---|
| `@OpenApi` | method | Container holding one or more `@OpenApiOperation` entries for the method. |
| `@OpenApiOperation` | annotation member | Summary, description, operation id, tags, deprecation, hidden flag, parameters, responses and request body. |
| `@OpenApiParameter` | annotation member | One parameter: `name`, `in`, `description`, `required`, `example`, `deprecated`. |
| `@OpenApiRequestBody` | annotation member | Request body: `description`, `required`, `mediaType`, `example`, `exampleName`. |
| `@OpenApiResponse` | annotation member | One response: `code`, `description`, `mediaType`, `example`, `exampleName`. |
| `@OpenApiTag` | type | A tag name and description; repeatable through `@OpenApiTags`. |

`@OpenApiOperation` defaults: `in` is `query`, `code` is `200`, `mediaType` is `application/json`, `exampleName` is `example`, request bodies default to `required = true`, responses to `200`.

## Example

```java
package app;

import cc.asylum.iridium.web.controller.RestController;
import cc.asylum.iridium.web.controller.mapping.GET;
import cc.asylum.iridium.web.controller.mapping.POST;
import cc.asylum.iridium.web.openapi.annotation.*;
import cc.asylum.iridium.web.response.Response;

@OpenApiTag(name = "Customers", description = "Customer lookup and creation.")
@RestController("/customers")
public final class CustomerController {

  @OpenApi({
    @OpenApiOperation(
      operationId = "getCustomer",
      summary = "Get a customer",
      tags = {"Customers"},
      parameters = @OpenApiParameter(
        name = "id", in = "path", required = true, example = "42"),
      responses = @OpenApiResponse(
        code = "200",
        description = "The customer.",
        example = "{\"id\":\"42\",\"name\":\"Ada\"}",
        exampleName = "customer"))
  })
  @GET("/{id}")
  public Response<Customer> get(final String id) {
    return Response.ok(new Customer(id, "Ada"));
  }

  @OpenApi({
    @OpenApiOperation(
      operationId = "createCustomer",
      summary = "Create a customer",
      tags = {"Customers"},
      requestBody = @OpenApiRequestBody(
        description = "The customer to create.",
        example = "{\"name\":\"Ada\"}"),
      responses = {
        @OpenApiResponse(code = "201", description = "Created."),
        @OpenApiResponse(code = "400", description = "Invalid input.")
      })
  })
  @POST
  public Response<Customer> create(final Customer customer) {
    return Response.status(201).body(customer);
  }
}
```

## Metadata model

The generated provider returns plain documentation objects that the service later maps onto swagger-core models.

| Type | Represents |
|---|---|
| `OpenApiMetadataProvider` | `operations()` and optional `tags()`; discovered with `ServiceLoader`. |
| `OpenApiOperationDoc` | Method + path, operation id, summary, description, tags, deprecated/hidden, parameters, request body, responses. |
| `OpenApiParameterDoc` | Name, location, description, required, example, deprecated. |
| `OpenApiRequestBodyDoc` | Description, required, media type, example, example name. |
| `OpenApiResponseDoc` | Status code, description, media type, example, example name. |
| `OpenApiTagDoc` | Tag name and description. |

Each type has fluent setters (for example `summary(...)`, `parameter(...)`, `response(...)`), so providers can be built by hand if you do not want the annotation processor.

## Processor and generation

`OpenApiProcessor` is a `@Service` annotation processor for `@RestController`, `@OpenApi`, `@OpenApiTag` and `@OpenApiTags`. It:

1. collects `@RestController` classes and interfaces;
2. reads the controller's route prefix and each method's `@HttpMapping` (for example `@GET`);
3. reads the method's `@OpenApi` entries and merges them into one `OpenApiOperationDoc`;
4. collects `@OpenApiTag` entries declared on the controller;
5. generates `OpenApiMetadataGenerated`, which implements `OpenApiMetadataProvider`, and writes its service file.

Only methods carrying `@OpenApi` get documentation metadata. Undocumented routes still appear in the final document, but with a derived operation id and a default `200 OK` response.

`@OpenApi` entries are merged, so a method may be described across several entries if that reads better. Path parameters are derived from `{name}` route segments and merged with documented parameters of the same location and name.

## OpenApiService

`OpenApiService` loads every `OpenApiMetadataProvider` on the classpath and delegates to `OpenApiDocumentBuilder` and `OpenApiOperationMapper`. `buildOpenApi(OpenApiConfig, Router)` indexes operations by HTTP method and normalized path (deduplicating tags by name) and then walks the router:

- each route becomes one operation;
- path parameters come from `{name}` segments and are always required;
- the default response is `200 OK`, replaced when the operation documents responses;
- documented examples are parsed as JSON when valid, otherwise kept as strings; XML media types get an XML schema hint;
- operations marked `hidden` are skipped;
- a route whose HTTP method swagger-core does not recognize is logged and skipped rather than failing startup.

The resulting document is an `io.swagger.v3.oas.models.OpenAPI`.

## Configuration and serving

`OpenApiConfig` is `@ConfigurationProperties("iridium.openapi")`:

| Key | Default |
|---|---|
| `iridium.openapi.title` | `Iridium API` |
| `iridium.openapi.version` | `1.0.0` |

`OpenApiController` is a `@RestController("/api-docs")` wired with `OpenApiConfig`, `Router`, and `OpenApiService`. It exposes two GET endpoints:

| Route | Response |
|---|---|
| `GET /api-docs` | Swagger UI HTML served through the Views API (`swagger-ui` view), loading `swagger-ui-dist@5` from unpkg. |
| `GET /api-docs/openapi.json` | The OpenAPI document, serialized as pretty JSON and lazily cached in a thread-safe manner. |

## Integration with controllers

The spec is a projection of the live router, so it stays aligned with what the application actually serves. Documentation is keyed by the exact method and path that the route writer generates, which is why the processor reads `@RestController` prefixes and `@HttpMapping` annotations. Tag descriptions declared with `@OpenApiTag` are attached to the emitted tags.

The actuator module uses this same surface: its `ActuatorController` is a `@RestController("/actuator")` annotated with `@OpenApiTag` and `@OpenApi` operations.

## See also

- [Web routing](web/routing.md)
- [Web responses](web/responses.md)
- [Actuator](actuator.md)
- [Serialization](serialization.md)
- [Reference: modules](reference/modules.md)
