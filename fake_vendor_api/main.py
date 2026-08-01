"""
A tiny standalone FastAPI app that simulates a vendor WITH an API.
Run separately on port 9001: uvicorn fake_vendor_api.main:app --port 9001
In-memory storage only -- this is a test double, not a real product.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI(title="Fake Vendor API")

_users = {}  # user_id -> dict


class UserIn(BaseModel):
    user_id: str
    email: str
    full_name: str


@app.get("/users/{user_id}")
def get_user(user_id: str):
    if user_id not in _users:
        raise HTTPException(status_code=404, detail="User not found")
    return _users[user_id]


@app.post("/users")
def create_user(user: UserIn):
    if user.user_id in _users:
        raise HTTPException(status_code=409, detail="User already exists")
    _users[user.user_id] = user.model_dump()
    return _users[user.user_id]


@app.put("/users/{user_id}")
def update_user(user_id: str, fields: dict):
    if user_id not in _users:
        raise HTTPException(status_code=404, detail="User not found")
    _users[user_id].update(fields)
    return _users[user_id]


@app.delete("/users/{user_id}")
def delete_user(user_id: str):
    if user_id not in _users:
        raise HTTPException(status_code=404, detail="User not found")
    del _users[user_id]
    return {"deleted": user_id}
