from fastapi import FastAPI
from pymongo import MongoClient

app = FastAPI()

# Connect to Mongo
client = MongoClient("mongodb://localhost:27018/")
db = client["claims"]


@app.get("/claims/summary")
def get_claim_summary(member_id: int):
    summary = db["claims_summary"].find_one({"member_id": member_id}, {"_id": 0})
    return summary if summary else {"error": "No summary found"}


@app.get("/claims/by-group")
def get_claims_by_group(group_id: int):
    # Join member → claims_detail
    members = db["claims_detail"].find({"member_id": group_id}, {"_id": 0})
    return list(members)


@app.get("/claims/status-counts")
def get_status_counts():
    pipeline = [{"$group": {"_id": "$claim_status", "count": {"$sum": 1}}}]
    results = list(db["claims_detail"].aggregate(pipeline))
    return {r["_id"]: r["count"] for r in results}
