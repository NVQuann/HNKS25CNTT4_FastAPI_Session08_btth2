from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
import re

app = FastAPI()


assets = [
    {
        "id": 1,
        "serial_number": "SN-MAC-01",
        "model": "MacBook Pro M3",
        "stock_available": 5,
        "status": "READY"
    },
    {
        "id": 2,
        "serial_number": "SN-DELL-02",
        "model": "Dell UltraSharp 27",
        "stock_available": 10,
        "status": "READY"
    },
    {
        "id": 3,
        "serial_number": "SN-THINK-03",
        "model": "ThinkPad X1 Carbon",
        "stock_available": 0,
        "status": "REPAIRING"
    }
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": "2026-07-01",
        "duration_months": 12
    }
]


class Asset(BaseModel):
    serial_number: str
    model: str = Field(min_length=2, max_length=255)
    stock_available: int = Field(ge=0)
    status: str


class Allocation(BaseModel):
    asset_id: int
    employee_email: str
    allocated_quantity: int = Field(gt=0)
    start_date: date
    duration_months: int


@app.post("/assets")
def create_asset(asset: Asset):

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(400, "Invalid status")

    for a in assets:
        if a["serial_number"].lower() == asset.serial_number.lower():
            raise HTTPException(400, "Serial number already exists")

    new_asset = asset.dict()
    new_asset["id"] = len(assets) + 1

    assets.append(new_asset)

    return new_asset


@app.get("/assets")
def get_assets(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    min_stock: Optional[int] = None
):

    result = assets

    if keyword:
        result = [
            a for a in result
            if keyword.lower() in a["serial_number"].lower()
            or keyword.lower() in a["model"].lower()
        ]

    if status:
        result = [
            a for a in result
            if a["status"] == status
        ]

    if min_stock is not None:
        result = [
            a for a in result
            if a["stock_available"] >= min_stock
        ]

    return result


@app.get("/assets/{asset_id}")
def get_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            return a

    raise HTTPException(404, "Asset not found")


@app.put("/assets/{asset_id}")
def update_asset(asset_id: int, asset: Asset):

    if asset.status not in ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]:
        raise HTTPException(400, "Invalid status")

    for i in range(len(assets)):

        if assets[i]["id"] == asset_id:

            for a in assets:
                if (
                    a["serial_number"].lower() == asset.serial_number.lower()
                    and a["id"] != asset_id
                ):
                    raise HTTPException(400, "Serial number already exists")

            assets[i] = asset.dict()
            assets[i]["id"] = asset_id

            return assets[i]

    raise HTTPException(404, "Asset not found")


@app.delete("/assets/{asset_id}")
def delete_asset(asset_id: int):

    for a in assets:
        if a["id"] == asset_id:
            assets.remove(a)
            return {"message": "Deleted successfully"}

    raise HTTPException(404, "Asset not found")


@app.post("/allocations")
def create_allocation(allocation: Allocation):

    asset = None

    for a in assets:
        if a["id"] == allocation.asset_id:
            asset = a
            break

    if asset is None:
        raise HTTPException(400, "Asset does not exist")

    if asset["status"] != "READY":
        raise HTTPException(400, "Asset is not ready")

    if allocation.allocated_quantity > asset["stock_available"]:
        raise HTTPException(400, "Not enough stock available")

    email_pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'

    if not re.match(email_pattern, allocation.employee_email):
        raise HTTPException(400, "Invalid email")

    if allocation.duration_months < 1 or allocation.duration_months > 12:
        raise HTTPException(
            400,
            "Duration must be between 1 and 12 months"
        )

    new_allocation = allocation.dict()

    new_allocation["id"] = len(allocations) + 1
    new_allocation["start_date"] = str(allocation.start_date)

    allocations.append(new_allocation)

    asset["stock_available"] -= allocation.allocated_quantity

    if asset["stock_available"] == 0:
        asset["status"] = "ALLOCATED"

    return new_allocation


@app.get("/allocations")
def get_allocations():
    return allocations