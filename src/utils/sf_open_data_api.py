import requests
from src.storage_manager import StorageManager

## TODO - figure out more formal way to do file storage. 
def download_dataset_from_api(dataset_id: str):
    
    # Construct the SODA API URL
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"

    print(f"Downloading dataset {dataset_id} from {url}")

    # Parameters: limit rows, or page through with $offset
    params = {
        "$limit": 1000,   # number of rows per page (max ~50k depending on endpoint)
        "$offset": 0
    }

    rows = []
    for _ in range(10):  # TODO - think about better way of handling really large datasets
        print(f"Fetching page {_} of {dataset_id}")
        r = requests.get(url, headers={}, params=params, timeout=60)
        print(f"Response: {r.status_code}")
        r.raise_for_status()
        batch = r.json()
        if not batch:
            print('done')
            break
        rows.extend(batch)
        print(f"Fetched {len(batch)} rows, total {len(rows)}")
        params["$offset"] += params["$limit"]


    storage_manager = StorageManager()
    storage_manager.save_json(rows, dataset_id)

    return dataset_id
 