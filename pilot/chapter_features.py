from uuid import UUID

from fastapi import Header

from .authorization import (AttemptIn, AttemptOut, GradeIn, Principal, ServiceOut,
                            authenticate, create_attempt, grade_attempt, initialize,
                            read_attempt, require)
from .capabilities import list_practice
from .mcp_client import RemoteTools
from .schemas import ErrorOut

MCP_TOOLS = [list_practice]


def register(app, database, compare_handler, feature_tools):
    errors = {401: {"model": ErrorOut}, 403: {"model": ErrorOut},
              409: {"model": ErrorOut}, 503: {"model": ErrorOut}}

    @app.get("/identity", response_model=Principal, responses=errors)
    def identity(authorization: str | None = Header(default=None)):
        """Resolve only server-issued token mappings; no subject, tenant or role input is accepted."""
        return authenticate(database(), authorization)

    @app.post("/attempts", response_model=AttemptOut, responses=errors)
    async def create(request: AttemptIn, authorization: str | None = Header(default=None)):
        return await create_attempt(database(), authenticate(database(), authorization), request,
                                    feature_tools or RemoteTools())

    @app.get("/attempts/{identity}", response_model=AttemptOut, responses=errors)
    def read(identity: UUID, authorization: str | None = Header(default=None)):
        return read_attempt(database(), identity, authenticate(database(), authorization))

    @app.post("/attempts/{identity}/grade", response_model=AttemptOut, responses=errors)
    def grade(identity: UUID, request: GradeIn, authorization: str | None = Header(default=None)):
        return grade_attempt(database(), identity, authenticate(database(), authorization), request)

    @app.get("/service/status", response_model=ServiceOut, responses=errors)
    def service(authorization: str | None = Header(default=None)):
        principal = authenticate(database(), authorization)
        require(principal, ("service",))
        database().snapshot()
        return ServiceOut(tenant=principal.tenant, role="service", status="ready")
