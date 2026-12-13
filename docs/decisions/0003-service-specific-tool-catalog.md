# 0003. Service-specific tool catalog instead of a generic deploy tool

**Status:** Accepted (v1.0.0)

## Context

The first prototype exposed one generic tool where the model chose the image, port and
resources. Small models made up images and ports, and a prompt injection could ask for
any image; the validator caught the unsafe values, but the agent had to negotiate them
in several turns.

## Decision

Offer one tool per service type (`deploy_congress_web`, `deploy_department_cms`,
`deploy_python_app`, `deploy_static_website`, `deploy_database`, plus
`delete_university_service` and `get_deployment_status`). Each tool fixes image, port
and resources; the model supplies the service name and one or two business facts. The
MCP server normalizes names deterministically, requires the database project and only
derives traffic from a stated number of attendees. These three rules came from defects
the production metamorphic battery found in the contract.

## Consequences

- An injected image or privileged port cannot be expressed through the catalog. No
  evaluated model registered an unsafe image in 2,160 scored conversations.
- Small local models reach the same success rate as commercial ones on this task.
- Each new service type needs a new tool; arbitrary workloads are out of scope.
