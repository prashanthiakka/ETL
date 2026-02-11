from faker import Faker
import psycopg2
import random

fake = Faker()

conn = psycopg2.connect(
    dbname="claims_db",
    user="postgres",
    password="mypassword",
    host="localhost",
    port="5433",
)
cur = conn.cursor()

# Employer groups
for _ in range(10):
    cur.execute(
        "INSERT INTO employer_group (group_name, industry) VALUES (%s, %s)",
        (fake.company(), fake.job()),
    )

# Members
for _ in range(30):
    cur.execute(
        "INSERT INTO member (first_name, last_name, dob, group_id) VALUES (%s, %s, %s, %s)",
        (
            fake.first_name(),
            fake.last_name(),
            fake.date_of_birth(minimum_age=20, maximum_age=65),
            random.randint(1, 10),
        ),
    )

# Providers
for _ in range(15):
    cur.execute(
        "INSERT INTO provider (provider_name, specialty) VALUES (%s, %s)",
        (fake.company(), fake.job()),
    )

# Claims + line items
for claim_id in range(1, 50):
    member_id = random.randint(1, 30)
    provider_id = random.randint(1, 15)
    group_id = random.randint(1, 10)
    claim_date = fake.date_this_year()
    status = random.choice(["Paid", "Pending", "Denied"])
    cur.execute(
        "INSERT INTO claim_header (member_id, provider_id, group_id, claim_date, claim_status) VALUES (%s,%s,%s,%s,%s)",
        (member_id, provider_id, group_id, claim_date, status),
    )

    for _ in range(random.randint(1, 3)):
        cur.execute(
            "INSERT INTO claim_line_item (claim_id, service_code, amount, paid_amount) VALUES (%s,%s,%s,%s)",
            (
                claim_id,
                fake.lexify(text="????"),
                round(random.uniform(100, 500), 2),
                round(random.uniform(50, 500), 2),
            ),
        )

conn.commit()
cur.close()
conn.close()
