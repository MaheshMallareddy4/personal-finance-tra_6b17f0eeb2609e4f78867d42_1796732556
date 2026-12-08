"""REST controllers and request/response contracts."""
from contextlib import asynccontextmanager
from datetime import date
import os
import re
import sqlite3
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from .database import Database, TransactionRepository
from .domain import Expense, Income, parse_money
from .security import AuthService, hash_password


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: SecretStr = Field(min_length=12, max_length=128)


class Registration(Credentials):
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$",
                          description="Single currency label; two decimal places; no conversion.")


class UserOut(BaseModel):
    id: int
    username: str
    currency: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class CategoryIn(Input):
    name: str = Field(min_length=1, max_length=60)

    @field_validator("name")
    @classmethod
    def normalize(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("category name cannot be blank")
        return value


class CategoryOut(CategoryIn):
    id: int


class TransactionIn(Input):
    kind: Literal["income", "expense"]
    amount: str = Field(max_length=32, examples=["125.50"],
                        description="Positive decimal string, at most two fractional digits.")
    category_id: int = Field(gt=0, strict=True)
    occurred_on: date
    description: str = Field(default="", max_length=500)

    @field_validator("amount")
    @classmethod
    def valid_amount(cls, value):
        parse_money(value)
        return value

    @field_validator("occurred_on", mode="before")
    @classmethod
    def iso_date(cls, value):
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("use an ISO date YYYY-MM-DD")
        return value

    def to_domain(self):
        model = Income if self.kind == "income" else Expense
        return model(parse_money(self.amount), self.category_id, self.occurred_on, self.description)


class TransactionOut(BaseModel):
    id: int
    kind: Literal["income", "expense"]
    amount: str
    category_id: int
    occurred_on: date
    description: str


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    limit: int
    offset: int


class CategoryTotals(BaseModel):
    category_id: int
    income: str
    expense: str
    balance: str


class ReportOut(BaseModel):
    currency: str
    count: int
    income: str
    expense: str
    balance: str
    by_category: list[CategoryTotals]


def date_filters(start: date | None = None, end: date | None = None,
                 category_id: Annotated[int | None, Query(gt=0)] = None,
                 kind: Literal["income", "expense"] | None = None):
    if start and end and start > end:
        raise HTTPException(422, "start must be on or before end")
    return dict(start=start, end=end, category_id=category_id, kind=kind)


PositiveId = Annotated[int, Path(gt=0)]


def create_app(database_path: str | None = None) -> FastAPI:
    database = Database(database_path or os.getenv("DATABASE_PATH", "data/finance.db"))
    repository = TransactionRepository(database)
    auth = AuthService(database)

    @asynccontextmanager
    async def lifespan(app):
        database.initialize()
        yield

    app = FastAPI(title="Personal Finance Tracker API", version="1.0.0", lifespan=lifespan,
                  description="Authenticated income and expense tracking with exact money and SQL persistence.",
                  responses={401: {"description": "Missing, invalid or expired bearer token"},
                             404: {"description": "Resource not found for current user"},
                             409: {"description": "Duplicate name or relational constraint conflict"}})
    app.state.database = database
    bearer = HTTPBearer(auto_error=False)

    def credentials(value: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        if not value or value.scheme.lower() != "bearer":
            raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
        return value.credentials

    def current_user(token: Annotated[str, Depends(credentials)]):
        user = auth.user_for(token)
        if user is None:
            raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
        return user

    User = Annotated[dict, Depends(current_user)]

    @app.exception_handler(sqlite3.IntegrityError)
    async def conflict_handler(request, exc):
        return JSONResponse(status_code=409, content={"detail": "Duplicate value or invalid relational reference"})

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request, exc):
        # Do not echo submitted passwords or arbitrary bodies in validation errors.
        errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        with database.connect() as connection:
            connection.execute("SELECT 1")
        return {"status": "ok"}

    @app.post("/auth/register", status_code=201, response_model=UserOut, tags=["authentication"])
    def register(body: Registration):
        with database.connect() as connection:
            cursor = connection.execute("INSERT INTO users(username,password_hash,currency) VALUES(?,?,?)",
                                        (body.username, hash_password(body.password.get_secret_value()), body.currency))
            return dict(id=cursor.lastrowid, username=body.username, currency=body.currency)

    @app.post("/auth/login", response_model=TokenOut, tags=["authentication"])
    def login(body: Credentials, response: Response):
        result = auth.login(body.username, body.password.get_secret_value())
        if result is None:
            raise HTTPException(401, "Invalid username or password", headers={"WWW-Authenticate": "Bearer"})
        response.headers["Cache-Control"] = "no-store"
        return result

    @app.get("/auth/me", response_model=UserOut, tags=["authentication"])
    def me(user: User):
        return user

    @app.post("/auth/logout", status_code=204, tags=["authentication"])
    def logout(user: User, token: Annotated[str, Depends(credentials)]):
        auth.logout(token)
        return Response(status_code=204)

    @app.get("/categories", response_model=list[CategoryOut], tags=["categories"])
    def categories(user: User):
        with database.connect() as connection:
            return [dict(row) for row in connection.execute(
                "SELECT id,name FROM categories WHERE user_id=? ORDER BY name,id", (user["id"],))]

    @app.post("/categories", status_code=201, response_model=CategoryOut, tags=["categories"])
    def add_category(body: CategoryIn, user: User):
        with database.connect() as connection:
            cursor = connection.execute("INSERT INTO categories(user_id,name) VALUES(?,?)", (user["id"], body.name))
            return dict(id=cursor.lastrowid, name=body.name)

    @app.delete("/categories/{category_id}", status_code=204, tags=["categories"])
    def delete_category(category_id: PositiveId, user: User):
        with database.connect() as connection:
            deleted = connection.execute("DELETE FROM categories WHERE user_id=? AND id=?",
                                         (user["id"], category_id)).rowcount
            if not deleted:
                raise HTTPException(404, "Category not found")
        return Response(status_code=204)

    @app.post("/transactions", status_code=201, response_model=TransactionOut, tags=["transactions"])
    def add_transaction(body: TransactionIn, user: User):
        return repository.save(user["id"], body.to_domain())

    @app.get("/transactions", response_model=TransactionPage, tags=["transactions"])
    def transactions(user: User, filters: Annotated[dict, Depends(date_filters)],
                     limit: Annotated[int, Query(ge=1, le=100)] = 50,
                     offset: Annotated[int, Query(ge=0)] = 0):
        return dict(items=repository.list(user["id"], limit=limit, offset=offset, **filters), limit=limit, offset=offset)

    @app.get("/transactions/{transaction_id}", response_model=TransactionOut, tags=["transactions"])
    def transaction(transaction_id: PositiveId, user: User):
        result = repository.get(user["id"], transaction_id)
        if result is None:
            raise HTTPException(404, "Transaction not found")
        return result

    @app.put("/transactions/{transaction_id}", response_model=TransactionOut, tags=["transactions"])
    def replace_transaction(transaction_id: PositiveId, body: TransactionIn, user: User):
        result = repository.save(user["id"], body.to_domain(), transaction_id)
        if result is None:
            raise HTTPException(404, "Transaction not found")
        return result

    @app.delete("/transactions/{transaction_id}", status_code=204, tags=["transactions"])
    def delete_transaction(transaction_id: PositiveId, user: User):
        if not repository.delete(user["id"], transaction_id):
            raise HTTPException(404, "Transaction not found")
        return Response(status_code=204)

    @app.get("/reports/summary", response_model=ReportOut, tags=["reports"])
    def summary(user: User, filters: Annotated[dict, Depends(date_filters)]):
        return {"currency": user["currency"], **repository.report(user["id"], **filters)}

    return app


app = create_app()
