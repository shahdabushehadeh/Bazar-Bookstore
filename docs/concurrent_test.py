import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "http://localhost:5000/purchase/5"

def purchase(i):
    try:
        r = requests.post(URL, timeout=60)
        return {
            "request": i,
            "status": r.status_code,
            "result": r.json()
        }
    except Exception as e:
        return {"request": i, "error": str(e)}

with ThreadPoolExecutor(max_workers=6) as executor:
    futures = [executor.submit(purchase, i) for i in range(1, 7)]

    for future in as_completed(futures):
        print(future.result())
