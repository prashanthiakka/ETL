import psycopg2
import pymongo

# Connect to Postgres
pg_conn = psycopg2.connect(
    dbname="claims_db",
    user="postgres",
    password="mypassword",
    host="localhost",
    port="5433",  # matches docker-compose.yml
)
pg_cur = pg_conn.cursor()

# Connect to Mongo
mongo_client = pymongo.MongoClient("mongodb://localhost:27018/")
mongo_db = mongo_client["claims"]

claims_detail = mongo_db["claims_detail"]
claims_summary = mongo_db["claims_summary"]

# Extract claims from Postgres
pg_cur.execute(
    """
    SELECT ch.claim_id, ch.member_id, ch.provider_id, ch.claim_status,
           li.line_item_id, li.service_code, li.amount
    FROM claim_header ch
    JOIN claim_line_item li ON ch.claim_id = li.claim_id
"""
)
rows = pg_cur.fetchall()

# Transform and load into Mongo
for row in rows:
    claim_doc = {
        "claim_id": row[0],
        "member_id": row[1],
        "provider_id": row[2],
        "claim_status": row[3],
        "line_item_id": row[4],
        "service_code": row[5],
        "amount": float(row[6]),
    }
    claims_detail.insert_one(claim_doc)

# Create summary by member
pipeline = [
    {
        "$group": {
            "_id": "$member_id",
            "total_claims": {"$sum": 1},
            "total_amount": {"$sum": "$amount"},
        }
    }
]
summary_results = list(claims_detail.aggregate(pipeline))

for s in summary_results:
    claims_summary.insert_one(
        {
            "member_id": s["_id"],
            "total_claims": s["total_claims"],
            "total_amount": s["total_amount"],
        }
    )

print("ETL completed successfully.")
