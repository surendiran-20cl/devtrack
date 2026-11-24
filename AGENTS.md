# DevTrack Agent Instructions

## Project purpose

DevTrack is a personal project and task management web application. A user can register, log in, and manage only their own projects and the tasks within those projects. Projects have a required name, optional description and due date, and progress calculated from completed tasks. Tasks have a required title, optional description and due date, a status (`todo`, `in_progress`, or `completed`), and a priority (`low`, `medium`, or `high`). The dashboard shows project and task totals, completed and pending task totals, and recently updated projects.

Keep the MVP focused on this workflow. Do not add collaboration, notifications, file uploads, comments, or other features unless the user asks.

## Technology stack

- Backend: Python and FastAPI.
- Persistence: SQLAlchemy ORM with SQLite for local development.
- Pages: Jinja2 templates, HTML, CSS, and only small amounts of JavaScript when needed.
- Tests: Pytest and FastAPI `TestClient`.

Prefer server-rendered pages and standard HTML forms. Do not introduce a separate frontend framework, JavaScript build chain, or additional infrastructure without a clear project need and an explanation to the user.

## Coding conventions

- Use clear, descriptive Python names and small functions that each have one obvious responsibility.
- Add Python type annotations to route parameters, service functions, and helpers when they improve clarity.
- Keep request handling in FastAPI route modules, database table definitions in the model layer, and reusable business rules in focused service/helper modules.
- Use Jinja2 template inheritance for the shared page layout; keep CSS in static files rather than embedding large styles in templates.
- Keep status and priority values as the stable lowercase values listed above; display human-friendly labels in pages.
- Validate user input on the server, even when HTML controls also constrain it.
- Avoid unnecessary abstractions and dependencies. Explain a new dependency before adding it.

## Database rules

- Use SQLAlchemy ORM for application queries and writes; do not build SQL statements by concatenating user input.
- Use a database transaction when an action makes multiple related writes that must be treated as one change (for example, creating related records or deleting a project and its tasks). Commit only when all required operations succeed; on an error, roll back so partial changes are not left behind.
- Keep the ownership relationships explicit: each project belongs to a user, and each task belongs to a project.
- Every project lookup or mutation must be scoped to the signed-in owner. Every task operation must verify the parent project belongs to that user as well as verifying the task belongs to that project.
- Do not persist project progress as an independently editable value. Calculate it from completed tasks; a project with no tasks has 0% progress.
- A task is pending when its status is `todo` or `in_progress`; completed tasks are counted separately.
- Update a project's `updated_at` when its own data changes and when one of its tasks changes, so dashboard recency reflects task activity.
- Deleting a project must also delete its tasks. Preserve and test this behavior with SQLite foreign-key enforcement enabled.
- Store optional due dates as calendar dates, not timestamps, unless the product requirements change.
- Keep the local database file and secrets out of version control. Use migrations if a migration system is adopted; do not silently rely on destructive table recreation to change an existing schema.

## API and page development rules

- This is a server-rendered application: routes normally return Jinja2 HTML pages or redirects after form submissions, not JSON APIs for a separate frontend.
- Use `GET` to display pages and forms. Use `POST` for form actions such as create, edit, delete, login, and logout; redirect after successful changes to avoid duplicate submissions on refresh.
- Require authentication on dashboard and data pages. Redirect unauthenticated users to login.
- Treat IDs from URLs and forms as untrusted. Check ownership on the server for every read, update, and delete; return a safe not-found response when a record is missing or belongs to another user.
- Keep validation feedback understandable and preserve entered form values where practical.
- Use Jinja2's default escaping. Never mark user-provided project or task text as safe HTML.
- Make forms accessible: associate a visible `<label>` with every form field, ensure all controls and actions are usable with a keyboard, preserve clear visible focus indicators, and use semantic HTML elements appropriate to the page structure and actions.
- Ask before changing public route behavior or replacing server-rendered pages with a different architecture.

## Testing expectations

- Add or update Pytest tests for changed behavior. Use FastAPI `TestClient` for route, form, authentication, and rendered-page behavior.
- Use a separate temporary SQLite database for tests; tests must not modify the developer's local database.
- Cover core project and task create/view/edit/delete flows, dashboard counts and progress, and project deletion cascading to tasks.
- Include two-user ownership tests: a second user must not view, edit, or delete another user's project or its tasks.
- Test invalid required fields and invalid status/priority values at the server boundary.
- Run the relevant tests, then the full test suite, before reporting an implementation task complete. If tests cannot run, report the exact blocker and which tests remain unrun; never claim they passed without running them.

## Security requirements

- Store only password hashes made with a suitable password-hashing library; never log or persist plaintext passwords.
- Use server-side sessions with a secret supplied through local environment configuration, not committed source code. Set appropriate cookie flags (`HttpOnly`, `SameSite`, and `Secure` when deployed over HTTPS).
- Configure a sensible session expiration so inactive sessions do not remain valid indefinitely. Logout must invalidate the server-side session, and session data must contain only what is needed to identify the signed-in user; never store passwords, password hashes, or other sensitive information in it.
- Protect state-changing forms against CSRF before exposing the app to other users or deploying it.
- Enforce user ownership in backend queries and actions; hiding links in templates is not an access-control check.
- Use SQLAlchemy parameterized operations, validate status/priority against the allowed values, and escape user text in templates.
- Keep secret files and local SQLite data out of Git. Do not include real credentials in examples or logs.
- Before deployment, use HTTPS, secure cookie settings, CSRF protection, backups, and a production-appropriate database configuration.

## Explain major changes

DevTrack is a learning project for someone with basic Python, FastAPI, and SQL knowledge who is new to frontend development and AI coding agents. Before making a major architectural, database, authentication, or frontend change, explain in plain language what will change, why it is needed, how it fits this app, and the simpler alternative considered. For completed work, summarize the files/behavior changed and any important trade-offs without assuming advanced background knowledge.

## Before completing a task

- Run the tests relevant to the change and the full Pytest suite before declaring an implementation task complete.
- Check that the requested behavior still matches the DevTrack MVP and that ownership checks remain intact.
- Summarize what changed and the test commands/results. If a command could not run, say why and do not imply successful verification.
- Do not run tests or other project commands when the user explicitly asks not to run commands; explain that verification was skipped at the user's request.
