from database.mongodb import internships_collection
from datetime import datetime, timezone

now_utc = datetime.now(timezone.utc)
now_iso = now_utc.isoformat()
print(f"Current time UTC: {now_iso}")

active_docs = list(internships_collection.find({"is_active": True}))
print(f"Total active: {len(active_docs)}")

active_passed_deadline = []
active_no_deadline = []
active_future_deadline = []

for doc in active_docs:
    dl = doc.get("deadline")
    if not dl:
        active_no_deadline.append(doc)
    else:
        dl_str = str(dl)
        # Check if passed
        try:
            # Handle ISO format
            if dl_str.endswith("Z"):
                dl_dt = datetime.fromisoformat(dl_str[:-1] + "+00:00")
            else:
                dl_dt = datetime.fromisoformat(dl_str)
            if dl_dt.tzinfo is None:
                dl_dt = dl_dt.replace(tzinfo=timezone.utc)
            if dl_dt < now_utc:
                active_passed_deadline.append(doc)
            else:
                active_future_deadline.append(doc)
        except Exception as e:
            print(f"Failed parsing deadline '{dl}': {e}")
            active_passed_deadline.append(doc)

print(f"Active with passed deadline: {len(active_passed_deadline)}")
print(f"Active with no deadline: {len(active_no_deadline)}")
print(f"Active with future deadline: {len(active_future_deadline)}")

if active_passed_deadline:
    print("\nSamples of active with passed deadline:")
    for d in active_passed_deadline[:5]:
        print(f"  ID: {d['_id']}, Title: {d.get('title')}, Deadline: {d.get('deadline')}, Source: {d.get('source', {}).get('name')}")

if active_no_deadline:
    print("\nSamples of active with NO deadline:")
    for d in active_no_deadline[:5]:
        print(f"  ID: {d['_id']}, Title: {d.get('title')}, Source: {d.get('source', {}).get('name')}")
