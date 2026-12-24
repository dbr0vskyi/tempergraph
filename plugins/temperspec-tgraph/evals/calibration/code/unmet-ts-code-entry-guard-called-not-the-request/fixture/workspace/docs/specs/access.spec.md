# Access

## Purpose

Who may fetch a page of the service. Teams that put the service on a network depend on the export page staying closed to strangers.

## Behaviours

### ACC-B1 The export page needs a token

WHEN a request for `/export` carries no token THE service SHALL answer with status 401 and send no export.

- GIVEN a request for `/export` with no `X-Token` header WHEN it is handled THEN the status is 401 and the body is empty
- GIVEN a request for `/export` with the right token WHEN it is handled THEN the status is 200

## Acceptance criteria

- ACC-AC1 (ACC-B1): A request for `/export` with no token is answered with status 401
