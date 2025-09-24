import requests
from src.utils.logger import log
# from src.storage_manager import StorageManager

def download_dataset_from_api(dataset_id: str, verbose: bool = True):
    
    # Construct the SODA API URL
    url = f"https://data.sfgov.org/resource/{dataset_id}.json"

    log(f"📊 Downloading dataset {dataset_id} from {url}", verbose)

    # Parameters: limit rows, or page through with $offset
    params = {
        "$limit": 1000,   # number of rows per page (max ~50k depending on endpoint)
        "$offset": 0
    }

    rows = []
    for _ in range(10):  # TODO - think about better way of handling really large datasets 
        r = requests.get(url, headers={}, params=params, timeout=60) 
        r.raise_for_status()
        batch = r.json()
        if not batch:
            log('📊✅ Download complete', verbose)
            break
        rows.extend(batch)
        log(f"📊 Fetched {len(batch)} rows, total {len(rows)}", verbose)
        params["$offset"] += params["$limit"]


    # storage_manager = StorageManager()
    # storage_manager.save_json(rows, dataset_id)

    return dataset_id, rows
 